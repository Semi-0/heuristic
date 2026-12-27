(ns observatory.allocation-remote-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [graph.json :as json]
            [observatory.allocation :as a]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote :as remote]
            [observatory.allocation-runtime :as runtime]
            [observatory.allocation-test :refer [prepared await-signal]]
            [observatory.allocation-trace :as public]
            [observatory.isolate :as isolate]
            [observatory.site :as site]
            [observatory.trace :as trace])
  (:import [com.sun.net.httpserver HttpServer HttpHandler]
           [java.io IOException]
           [java.net InetSocketAddress]
           [java.util.concurrent CountDownLatch Executors]))

(defn- send-json! [exchange value]
  (let [data (.getBytes (json/write-json value) "UTF-8")]
    (.sendResponseHeaders exchange 200 (alength data))
    (with-open [out (.getResponseBody exchange)] (.write out data))))

(defn with-provider [roles run & [{:keys [identify reply]}]]
  ;; The client socket can disappear while the server still owns work.
  ;; The fixture's release channel reads server state independently.
  (let [server (HttpServer/create (InetSocketAddress. "127.0.0.1" 0) 0)
        pool (Executors/newFixedThreadPool 5)
        gates #(zipmap roles (repeatedly (fn [] (CountDownLatch. 1))))
        started (gates) allow (gates) done (gates)
        state (atom {}) ids (atom {}) peak (atom 0)
        running #(count (filter #{"running"} (vals @state)))
        url (str "http://127.0.0.1:" (.getPort (.getAddress server)))
        observe (fn [id]
                  (let [conn (.openConnection (java.net.URL. (str url "/receipt/" id)))]
                    (.setConnectTimeout conn 2000)
                    (.setReadTimeout conn 2000)
                    (json/read-json (slurp (.getInputStream conn)))))]
    (.setExecutor server pool)
    (.createContext server "/receipt/"
      (reify HttpHandler
        (handle [_ exchange]
          (let [id (subs (.getPath (.getRequestURI exchange)) (count "/receipt/"))]
            (send-json! exchange {:request-id id :state (get @state id "unknown")})))))
    (.createContext server "/v1/chat/completions"
      (reify HttpHandler
        (handle [_ exchange]
          (let [id (.getFirst (.getRequestHeaders exchange) "X-Request-Id")
                body (json/read-json (slurp (.getRequestBody exchange)))
                role (if identify (identify body) (get-in body [:messages 0 :content]))]
            (swap! ids assoc role id)
            (swap! state assoc id "running")
            (swap! peak max (running))
            (.countDown (started role))
            (when (= role "drop") (.close exchange))
            (.await (allow role))
            (swap! state assoc id "released")
            (.countDown (done role))
            (when-not (= role "drop")
              (try
                (send-json! exchange
                  {:choices [{:message {:content (if reply (reply role) (str "private " role))}
                              :finish_reason "stop"}]
                   :usage {:total_tokens 11}})
                (catch IOException _ nil)))))))
    (.start server)
    (try
      (run {:ids ids :peak peak :observe observe :running running :endpoint (str url "/v1")
            :transport (fn [disconnect? & [shared]]
                         (remote/completions {:endpoint (str url "/v1") :timeout-ms 30000
                                              :model "fixture" :disconnect-on-cancel? disconnect? :pool shared}
                           (fn [{:keys [role]}] [{:role "user" :content role}])))
            :started #(await-signal (started %))
            :allow #(.countDown (allow %))
            :release (fn [role] (.countDown (allow role)) (await-signal (done role)))})
      (finally
        (doseq [gate (vals allow)] (.countDown gate))
        (.stop server 0)
        (.shutdownNow pool)))))

(defn- verify-replay! [journal id]
  (let [events @(:events journal)
        lost (first (filter #(= "unconfirmed" (:action %)) events))
        ack (first (filter #(= "confirmed" (:action %)) events))
        final (public/replay @prepared events)]
    (is (not (.contains (trace/encode events) id)))
    (is (not (re-find #"private|propose|inspect|derive|combine" (trace/encode events))))
    (is (= [[1 "W1"]] (:unconfirmed lost)))
    (is (= [1 "W1"] (:receipt ack)))
    (is (empty? (:busy final)))
    (is (zero? (:remaining final)))
    (is (thrown-with-msg? Exception #"diverged"
                          (public/replay @prepared (assoc-in events [(:seq ack) :action] "retired"))))
    (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
      (let [file (io/file dir "2-provider.jsonl")]
        (trace/record! file (fn [emit] (doseq [e events] (emit e))))
        (let [saved (trace/read-events file)]
          (is (= final (public/replay @prepared saved)))
          (site/export! (io/file dir "provider.html") [{:name (.getName file) :events saved}]))))))

(deftest disconnect-keeps-physical-slot
  (let [roles ["propose" "inspect" "derive" "combine"]
        p @prepared
        source (slurp (io/resource "observatory/fixtures/redirect.lain"))]
    (with-provider roles
      (fn [{:keys [transport ids started release observe peak running]}]
        (let [journal (trace/journal nil nil)
              rt (runtime/open! p {:capacity 2 :remaining 4 :roles roles} (transport true) journal)
              pool (isolate/pool 1 4)
              author (fn [text progress]
                       (let [sample (runtime/sample rt text {:progress progress})
                             reply (a/propose! p pool sample)]
                         (is (nil? (:error reply)) (str (:error reply)))
                         (runtime/submit! rt sample reply)))]
          (try
            (is (= ["propose" "inspect"] (:start (author source 0))))
            (is (and (started "propose") (started "inspect")))
            (is (= [[1 "propose"]] (:cancel (author nil 1))))
            (let [lost (runtime/receive! rt 10000)
                  id (:request-id lost)
                  current @(:board rt)]
              (is (= "unconfirmed" (:status lost)))
              (is (= id (get @ids "propose")))
              (is (= 2 (running)))
              (is (= 2 (count (:busy current))))
              (is (= 1 (count @(:threads rt))))
              (is (= 1 (get-in (runtime/sample rt nil {}) [:observations :unconfirmed])))
              (is (= "stale" (:status (a/finish p current (:request lost)))))
              (is (= "stale" (:status ((:arrive p) {:board current :request (:request lost)}))))
              (is (= "stale" (:status (runtime/confirm! rt (observe id)))))
              (is (= "stale" (:status (runtime/confirm! rt {:request-id (str (random-uuid))
                                                             :state "released"}))))
              (is (= current @(:board rt)))
              (is (empty? (:issued (runtime/continue! rt))))
              (is (release "inspect"))
              (is (= "private inspect" (get-in (runtime/receive! rt 10000) [:value :text])))
              (is (= ["derive"] (:start (runtime/continue! rt))))
              (is (started "derive"))
              (is (= 2 (running)))
              (is (nil? (get @ids "combine")))
              (is (release "propose"))
              (let [receipt (observe id)
                    result (runtime/confirm! rt receipt)]
                (is (= "retired" (:status result)))
                (is (= ["combine"] (:start result)))
                (is (started "combine"))
                (is (= "stale" (:status (runtime/confirm! rt receipt)))))
              (is (= 2 (running)))
              (is (= 2 @peak))
              (doseq [role ["derive" "combine"]]
                (is (release role))
                (is (= (str "private " role) (get-in (runtime/receive! rt 10000) [:value :text]))))
              (is (= 4 (count (set (vals @ids)))))
              (verify-replay! journal id))
            (finally
              (runtime/close! rt)
              (isolate/shutdown! pool))))))))

(defn- submit-team! [rt roles]
  (let [sample (runtime/sample rt nil {})]
    (runtime/submit! rt sample {:version (:version sample)
                                :plan {:team roles :credits roles :wake-ms 500}})))

(deftest ordinary-http-drains-through-terminal-reply
  (with-provider ["first" "second"]
    (fn [{:keys [transport started release peak]}]
      (let [rt (runtime/open! @prepared {:roles ["first" "second"] :remaining 2 :capacity 1}
                              (transport false) nil)]
        (try
          (submit-team! rt ["first"])
          (is (started "first"))
          (is (= ["second"] (:waiting (submit-team! rt ["second"]))))
          (is (nil? (runtime/receive! rt 0)))
          (is (release "first"))
          (let [r (runtime/receive! rt 10000)]
            (is (= "retired" (:status r)))
            (is (not (contains? r :value)))
            (is (= ["second"] (:start r))))
          (is (started "second"))
          (is (release "second"))
          (is (= "private second" (get-in (runtime/receive! rt 10000) [:value :text])))
          (is (= 1 @peak))
          (finally (runtime/close! rt)))))))

(deftest a-release-before-client-reconciliation-respects-ownership
  ;; The server can finish after the socket has gone but before the
  ;; owner observes its loss. Exercise both live and shutdown paths.
  (doseq [close-early? [false true]]
    (with-provider ["drop"]
      (fn [{:keys [ids transport started release observe]}]
        (let [shared (pool/open 1)
              other (pool/session shared)
              journal (trace/journal nil nil)
              rt (runtime/open! @prepared {:roles ["drop"] :capacity 1 :remaining 2}
                                (transport true shared) journal)]
          (try
            (submit-team! rt ["drop"])
            (is (started "drop"))
            (let [id (@ids "drop")]
              (is (= "stale" (:status (pool/report! shared (observe id)))))
              (is (release "drop"))
              (let [receipt (observe id)]
                (is (= "stale" (:status (pool/report! shared (assoc receipt :request-id "unknown")))))
                (is (= "queued" (:status @(future (pool/report! shared receipt)))))
                (is (= "stale" (:status (pool/report! shared receipt))))
                (is (= 1 (:outside (pool/snapshot other))))
                (is (not (runtime/reported? rt)))
                (when-not close-early?
                  (let [lost (runtime/receive! rt 5000)]
                    (is (= "unconfirmed" (:status lost)))
                    (is (= "unavailable" (:disposition lost)))
                    (is (= 1 (:outside (pool/snapshot other))))
                    (is (false? (:stranded (runtime/observe! rt ["drop"] []))))
                    (is (= ["W1"] (:eligible (last @(:events journal)))))
                    (is (false? (:stranded (public/replay @prepared @(:events journal)))))
                    (is (runtime/reported? rt))
                    (is (= {:status "confirmed" :request (:request lost)}
                           (select-keys (runtime/receive! rt 0) [:status :request])))
                    (is (not (runtime/reported? rt)))))
                (is (= {:status "closed"} (runtime/close! rt)))
                (is (zero? (:outside (pool/snapshot other))))
                (is (= "stale" (:status (pool/report! shared receipt))))))
            (finally
              (when-not @(:closed rt) (runtime/close! rt)))))))))

(deftest unexpected-connection-loss
  (with-provider ["drop"]
    (fn [{:keys [transport started ids running]}]
      (let [rt (runtime/open! @prepared {:roles ["drop"] :remaining 2 :capacity 1}
                              (transport false) nil)]
        (submit-team! rt ["drop"])
        (is (started "drop"))
        (is (= "unconfirmed" (:status (runtime/receive! rt 10000))))
        (is (= 1 (running)))
        (is (= 1 (:remaining @(:board rt))))
        (is (= {:status "unconfirmed" :request-ids [(get @ids "drop")]} (runtime/close! rt)))))))

(deftest detached-work-survives-solve-shutdown
  (with-provider ["drop" "inspect" "derive"]
    (fn [{:keys [transport ids started observe release peak running]}]
      (let [shared (pool/open 2)
            remote (transport false shared)
            old (runtime/open! @prepared {:roles ["drop"] :remaining 1 :capacity 2} remote nil)
            _ (submit-team! old ["drop"])
            _ (is (started "drop"))
            lost (runtime/receive! old 10000)
            id (:request-id lost)
            _ (is (= id (get @ids "drop")))
            _ (is (empty? (pool/unresolved shared)))
            _ (is (= "stale" (:status (pool/confirm! shared {:state "released" :request-id id}))))
            _ (is (= {:status "unconfirmed" :request-ids [id]} (runtime/close! old)))
            journal (trace/journal nil nil)
            roles ["inspect" "derive"]
            rt (runtime/open! @prepared {:roles roles :remaining 2 :capacity 2} remote journal)]
        (try
          (is (= #{id} (pool/unresolved shared)))
          (is (= [1 2 1 1] (mapv (:observations (runtime/sample rt nil {}))
                                  [:capacity :ceiling :outside :unresolved])))
          (is (= "stale" (:status (pool/confirm! shared (observe id)))))
          (is (= ["inspect"] (:start (submit-team! rt roles))))
          (is (started "inspect"))
          (is (= 2 (running)))
          (is (nil? (get @ids "derive")))
          (is (nil? (runtime/receive! rt 0)))
          (is (release "drop"))
          (let [receipt (observe id)
                signal (future (Thread/sleep 80) (pool/confirm! shared receipt))]
            (is (= "wake" (:status (runtime/receive! rt 5000))))
            (is (= "released" (:status @signal)))
            (is (= "stale" (:status (pool/confirm! shared receipt)))))
          (is (empty? (pool/unresolved shared)))
          (is (= ["derive"] (:start (runtime/continue! rt))))
          (is (started "derive"))
          (is (= 2 (running) @peak))
          (doseq [role roles]
            (is (release role))
            (is (= role (:role (runtime/receive! rt 10000)))))
          (let [events @(:events journal)
                final (public/replay @prepared events)]
            (is (empty? (:busy final)))
            (is (= [2 0] ((juxt :capacity :remaining) final)))
            (is (not (re-find #"inspect|derive|private|drop" (trace/encode events))))
            (is (not-any? #(.contains (trace/encode events) %) (vals @ids)))
            (is (thrown? Exception (public/replay @prepared (assoc-in events [1 :capacity] 2))))
            (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
              (let [file (io/file dir "shared.jsonl")]
                (trace/record! file (fn [emit] (doseq [e events] (emit e))))
                (let [saved (trace/read-events file)]
                  (is (= final (public/replay @prepared saved)))
                  (site/export! (io/file dir "shared.html") [{:name (.getName file) :events saved}])))))
          (finally (runtime/close! rt)))))))

(deftest stale-capacity-and-close-before-consumption
  (with-provider ["first" "second"]
    (fn [{:keys [ids transport started observe release peak]}]
      (let [shared (pool/open 1)
            open #(runtime/open! @prepared {:roles [%] :capacity 2 :remaining 1} (transport true shared) nil)
            a (open "first") b (open "second")
            sample (runtime/sample b nil {})]
        (try
          (submit-team! a ["first"])
          (is (started "first"))
          (is (= "stale" (:status (runtime/submit! b sample
                                    {:version (:version sample)
                                     :plan {:team ["second"] :credits ["second"] :wake-ms 500}}))))
          (is (= 1 (:remaining @(:board b))))
          (is (empty? @(:threads b)))
          (let [id (get @ids "first")]
            (is (= {:status "unconfirmed" :request-ids [id]} (runtime/close! a)))
            (is (= #{id} (pool/unresolved shared)))
            (let [result (submit-team! b ["second"])]
              (is (= 0 (get-in result [:board :capacity])))
              (is (= ["second"] (:waiting result)))
              (is (empty? (:start result)))
              (is (= 1 (get-in result [:board :remaining]))))
            (is (release "first"))
            (is (= "released" (:status (pool/confirm! shared (observe id)))))
            (is (= ["second"] (:start (runtime/continue! b))))
            (is (started "second"))
            (is (release "second"))
            (is (= "second" (:role (runtime/receive! b 10000))))
            (is (= 1 @peak)))
          (finally
            (when-not @(:closed a) (runtime/close! a))
            (runtime/close! b)))))))

(deftest concurrent-reservations-are-atomic
  (let [shared (pool/open 2)
        gate (CountDownLatch. 1)
        owners (repeatedly 4 #(pool/session shared))
        reserve (fn [owner]
                  (let [sample (pool/snapshot owner)]
                    (future
                      (.await gate)
                      (pool/reserve! owner sample {[1 "a"] (random-uuid) [1 "b"] (random-uuid)}))))
        jobs (mapv reserve owners)]
    (.countDown gate)
    (let [wins (mapv deref jobs)
          winner (nth owners (.indexOf wins true))]
      (is (= 1 (count (filter true? wins))))
      (is (= 2 (:outside (pool/snapshot (pool/session shared)))))
      (is (= 0 (:outside (pool/snapshot winner))))
      (is (thrown? Exception (pool/release! (pool/session shared) [1 "a"])))
      (pool/detach! winner [])
      (is (= 0 (:outside (pool/snapshot (pool/session shared))))))))

(deftest only-the-open-owner-can-confirm-live-cancellation
  (with-provider ["first" "second"]
    (fn [{:keys [ids transport started release observe peak]}]
      (let [shared (pool/open 1)
            rt (runtime/open! @prepared {:roles ["first" "second"] :capacity 2 :remaining 2}
                              (transport true shared) nil)]
        (try
          (submit-team! rt ["first"])
          (is (started "first"))
          (is (= ["second"] (:waiting (submit-team! rt ["second"]))))
          (let [lost (runtime/receive! rt 5000)
                id (get @ids "first")]
            (is (= "unconfirmed" (:status lost)))
            (is (= id (:request-id lost)))
            (is (= 1 (:outside (pool/snapshot (pool/session shared)))))
            (is (release "first"))
            (let [receipt (observe id)]
              (is (= "stale" (:status (pool/confirm! shared receipt))))
              (is (= "retired" (:status (runtime/confirm! rt receipt))))
              (is (= "stale" (:status (runtime/confirm! rt receipt)))))
            (is (empty? @(:threads rt)))
            (is (zero? (:outside (pool/snapshot (pool/session shared)))))
            (is (= ["second"] (:start (runtime/continue! rt))))
            (is (started "second"))
            (is (release "second"))
            (is (= "second" (:role (runtime/receive! rt 10000))))
            (is (= 1 @peak)))
          (finally (runtime/close! rt)))))))
