(ns tests.session-worker-test
  "Use the existing model worker with scripted, trusted source only."
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [lain-harness.model-io-session :as model]
            [lain-harness.soul-session :as soul]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.host :as host]
            [propagators.network :as net]
            [search.live :as live]
            [tests.live-test :as fixture]
            [world.primitives :as world]))

(defn- request! [owner version id]
  (let [output (promise)
        unsubscribe (host/observe!
                     owner (random-uuid)
                     (fn [s]
                       (let [reply (connected/payload (session/binding-value s 'worker:result))]
                         (when (= id (:response reply)) (deliver output reply)))))]
    (try
      (host/publish-input!
       owner (fn [s]
               [(session/publication-input (session/binding-cell s 'worker:request)
                 {:version version :packet {:id id :text "Return a number that gives 50 after adding 8."}})]))
      (let [result (deref output 15000 nil)]
        (when-not (= :admitted (:status result))
          (throw (ex-info "Trusted worker fixture did not compile" {:id id :status (:status result)})))
        (connected/payload
         (net/network-cell-strongest (session/network (host/current-session owner))
                                     (:source-result-reference (last (:accepted-forms result))))))
      (finally (unsubscribe)))))

(deftest optional-session-worker
  (let [root (.getCanonicalPath (io/file (System/getenv "OBS_ROOT") "../.."))
        run 'example:solve
        owner (live/open! (world/library @fixture/library "examples/session-goal.lain"))
        worker (host/open! (model/compiler {:display? false}))
        calls (atom [])
        transport (fn [{:keys [id]}]
                    (swap! calls conj id)
                    {:kind :reply :finish-reason "stop" :truncated? false
                     :text (case id "ask" "41" "repair" "(define witness (network [x] x)) (witness 42)")})]
    (try
      (host/extend! worker (soul/extension worker (atom [])))
      (host/extend! worker (model/declaration root "conversation-session.lain" {:transport transport}))
      (host/extend-source! worker (slurp (io/resource "examples/session-worker.lain")))
      (is (empty? @calls))
      (is (not= (session/session-identity (host/current-session owner))
                (session/session-identity (host/current-session worker))))
      (doseq [[version expected verdict] [[1 41 :suspended] [2 42 :completed]]]
        (let [[request] (fixture/requests owner run)
              kind (get-in (live/state owner run) [:machine :waiting (:ticket request) :state :request :kind])
              value (request! worker version (name kind))]
          (is (= expected value))
          (is (= verdict (get-in (live/submit! owner run (assoc request :value value)) [:machine :status])))))
      (is (= ["ask" "repair"] @calls))
      (is (true? (get-in (live/state owner run) [:machine :answers 0 :value])))
      (is (empty? (host/failures worker)))
      (finally (host/close! worker) (host/close! owner)))))
