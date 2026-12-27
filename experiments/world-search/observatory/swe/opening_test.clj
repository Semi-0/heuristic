(ns observatory.swe.opening-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [observatory.allocation :as allocation]
            [observatory.controller :as controller]
            [observatory.isolate :as isolate]
            [observatory.solve-port :as port]
            [observatory.swe.bridge :as bridge]
            [search.adapter :as search]))

(deftest metered-preparation
  (let [modules (mapv (fn [id] [id (slurp (io/resource (str "observatory/" id ".lain")))])
                      ["teams" "meter_limits"])
        query (search/prepare-query (search/open-flow (controller/compiler) modules) :next)
        base {:capacity 2 :ceiling 4 :configure {:planner-idle 0 :planner-uses 8}}
        selected (assoc (:configure base) :agents 2)]
    (is (= selected (query {:event base})))
    (let [renew (fn [status issued remaining]
                  (query {:event {:renewal {:status status :issued issued :remaining remaining}
                                  :ceiling 4}}))]
      (is (= {:prepare-allocation true} (renew "scheduled" 1 1)))
      (is (= {:prepare-allocation true} (renew "scheduled" 3 12)))
      (is (= {} (renew "scheduled" 0 1)))
      (is (= {} (renew "scheduled" 1 0)))
      (is (= {} (renew "invalid" 1 1))))
    (let [renew (fn [n issued]
                  (query {:event {:renewal {:status "scheduled" :issued issued :remaining 3
                                            :history n}}}))]
      (is (= {:prepare-allocation true} (renew 1 1)))
      (is (= {:prepare-allocation true :restore-allocation true} (renew 2 1)))
      (is (= {} (renew 2 0))))
    (is (= selected (query {:event (assoc base :counted-portfolio false)})))
    (is (= (assoc selected :prepare-allocation true)
           (query {:event (assoc base :counted-portfolio true)})))
    (is (= (assoc selected :agents 1 :prepare-allocation true)
           (query {:event (assoc base :ceiling 1 :counted-portfolio true)})))
    (is (= selected (query {:event base})))))

(deftest optional-replacement
  (let [policy (atom [])
        grant {:status "scheduled" :issued [{:role "agent"}] :remaining 3 :source "private"}
        request (fn [event] (swap! policy conj event) {:prepare-allocation true})
        prepared {:workers (isolate/pool 1 1)}
        workers (:workers prepared)
        closed (atom [])
        launched (atom [])
        start (fn [mode] {:id (count (swap! launched conj mode))})
        renew #(#'bridge/renew! request prepared grant)]
    (with-redefs [isolate/open! start
                  isolate/query! (fn [w _] (is (nil? (renew))) w)
                  isolate/close! #(swap! closed conj (:id %))]
      (is (nil? (#'bridge/renew! request nil grant)))
      (is (isolate/reserve! workers :history))
      (is (nil? (renew)))
      (is (:reserved (isolate/pooled-query! workers {})))
      (is (= [1] @closed))
      (is (empty? @policy))
      (is (nil? (#'bridge/renew! (constantly {}) prepared grant)))
      (with-redefs [isolate/open! (fn [_] (throw (java.io.IOException. "Unavailable")))]
        (is (false? (renew))))
      (is (true? (renew)))
      (is (nil? (renew)))
      (is (= [:history :history] @launched))
      (is (= (repeat 2 {:renewal {:status "scheduled" :issued 1 :remaining 3}}) @policy))
      (#'bridge/stop! {:preparation prepared})
      (is (= [1 2] @closed))
      (is (nil? (renew)))
      (is (= 2 (count @policy))))))

(deftest counted-turn-setup
  (let [executor (java.util.concurrent.Executors/newSingleThreadExecutor)
        started (promise) schedule (promise) release (promise)
        turns {:compose identity :remember identity}
        job (#'bridge/begin-turns executor #(do (deliver started true) @release turns))
        solver (atom {:rt {:board (atom {})} :first-worker (atom {:reserved true})
                      :turn-start job})
        request (fn [input]
                  (second (#'bridge/handle nil nil {} {:solver solver :preparation {}} nil input)))]
    (try
      (is (true? (deref started 2000 false)))
      (with-redefs [port/schedule! (fn [_ _] (deliver schedule true) {:status :scheduled})
                    port/events! (constantly [])]
        (let [order (future (request {:op "order"}))]
          (is (true? (deref schedule 2000 false)))
          (is (not (realized? order)))
          (is (nil? (:turns @solver)))
          (deliver release true)
          (let [reply (deref order 2000 {})]
            (is (= :scheduled (:status reply)))
            (is (nat-int? (get-in reply [:preparation :turns-ns])))
            (is (nat-int? (get-in reply [:preparation :turn-wait-ns]))))
          (is (identical? turns (:turns @solver)))
          (is (not (contains? @solver :turn-start)))
          (is (= :first (request {:op "remember" :entry :first})))
          (is (not (contains? (request {:op "order"}) :preparation)))))
      (finally (deliver release true) (.shutdownNow executor)))))

(deftest first-use-or-close
  (doseq [mode [:remember :abandon :error :incomplete]]
    (let [executor (java.util.concurrent.Executors/newSingleThreadExecutor)
          setup (#'bridge/prepare! {:prepare-turns true})
          calls (atom [])
          open! (fn []
                  (case mode
                    :error (throw (ex-info "cannot open private store" {}))
                    :incomplete {}
                    {:compose identity :remember #(swap! calls conj %) :closed #(swap! calls conj :closed)}))
          solver (atom {:turn-start (#'bridge/begin-turns executor open!)
                        :rt {:board (atom {})} :preparing (atom {})})
          env {:solver solver :preparation setup :executor executor
               :jobs (atom {}) :planners (isolate/pool 1 1)}
          ask #(#'bridge/handle nil nil {} env nil {:op "remember" :entry :first})]
      (is (false? (:reserved setup)))
      (with-redefs [port/close! (fn [{:keys [turns]}]
                                 (when-let [close (:closed turns)] (close))
                                 (swap! calls conj :retire))]
        (if (#{:error :incomplete} mode)
          (do (is (thrown? java.util.concurrent.ExecutionException (ask)))
              (is (thrown? java.util.concurrent.ExecutionException (#'bridge/stop! env)))
              (is (= [:retire] @calls)))
          (do (when (= mode :remember) (ask))
              (#'bridge/stop! env)
              (is (= (if (= mode :remember) [:first :closed :retire] [:closed :retire]) @calls)))))
      (is (.isShutdown executor))
      (is (nil? @(:workers setup)))
      (is (nil? @(:planners env))))))

(deftest abandoned-compiler
  (let [closed (atom [])
        launches (atom [])
        options {:prepare-allocation true}]
    (with-redefs [isolate/open! (fn [mode & _] (swap! launches conj mode) {:test true})
                  isolate/query! (fn [& _] (throw (AssertionError. "Unexpected query")))
                  isolate/close! #(swap! closed conj %)]
      (is (nil? (#'bridge/prepare! {})))
      (is (empty? @launches))
      (let [prepared (#'bridge/prepare! options)]
        (is (:reserved prepared))
        (#'bridge/stop! {:preparation prepared :solver (atom nil)})
        (is (nil? @(:workers prepared)))
        (is (= [{:test true}] @closed)))
      (is (thrown-with-msg? Exception #"Broken template"
            (#'bridge/portfolio! {:setup-query (constantly options)
                                 :portfolio (delay (throw (ex-info "Broken template" {})))} 2)))
      (is (= [:history :history] @launches))
      (is (= 2 (count @closed)))
      (let [prepared (#'bridge/prepare! options)]
        (with-redefs [port/close! (fn [_] (throw (ex-info "Closed late" {})))]
          (is (thrown-with-msg? Exception #"Closed late"
                (#'bridge/stop! {:preparation prepared :solver (atom {:workers (:workers prepared)})}))))
        (is (nil? @(:workers prepared)))
        (is (= 3 (count @closed)))))))

(deftest early-process-is-disposable
  (let [prepared (#'bridge/prepare! {:prepare-allocation true})
        pool (:workers prepared)
        process (:process (ffirst (:idle @pool)))
        query #(isolate/pooled-query! pool {:plan % :timed? true})]
    (try
      (is (:reserved prepared))
      (let [one (query "(define local-only 19) (define accepted local-only)")
            two (query "(define accepted local-only)")
            three (query "(define local-only 23) (define accepted local-only)")]
        (is (true? (:reserved one)))
        (is (pos? (:prepared-ns one)))
        (is (= 19 (get-in one [:answer :plan])))
        (is (get-in two [:answer :error]))
        (is (= 23 (get-in three [:answer :plan])))
        (is (= [1 2 3] (mapv :use [one two three]))))
      (finally (#'bridge/stop! {:preparation prepared})))
    (is (false? (.isAlive ^Process process)))
    (is (thrown? InterruptedException (query "(define accepted 7)")))))

(deftest revoke-before-first-use
  (let [prepared (#'bridge/prepare! {:prepare-allocation true})
        worker (ffirst (:idle @(:workers prepared)))]
    (try (is (:reserved prepared))
         (is (not (realized? (:ready worker))))
         (finally (#'bridge/stop! {:preparation prepared})))
    (is (false? (.isAlive ^Process (:process worker))))))

(defn- checkpoint []
  (allocation/declaration-input
    {:author ""}
    {:source "(define accepted 0)
              (define wake-on (data:vector))
              (define on-wake (network [rows board]
                (define saved (data:get board :n))
                (data:record :plan saved :wake wake-on
                  :then (network [new current]
                    (data:record :plan (+ saved (data:get current :n))
                                 :wake wake-on :then :resample)))))"
     :origin [{:n 2} {:n 10}]}))

(deftest restore-accepted-prefix-only
  (let [pool (isolate/pool 1 2)
        input (checkpoint)
        ask #(isolate/pooled-query! pool (assoc input :allow-resample true
                                                :timed? true :observations {:n %}))]
    (try
      (is (thrown? Exception (isolate/reserve! pool :history (assoc input :observations {:n 4}))))
      (is (isolate/reserve! pool :history input))
      (let [worker (ffirst (:idle @pool))
            finished (deref (get-in worker [:restoring :job]) 45000 :timeout)]
        (is (pos? (:duration finished)))
        (is (zero? (second (first (:idle @pool)))))
        (let [one (ask 3) two (ask 9)]
          (is (= [13 19] (mapv #(get-in % [:answer :plan]) [one two])))
          (is (= [false true] (mapv #(get-in % [:answer :reused]) [one two])))
          (is (= [1 2] (mapv :use [one two])))
          (is (= (:duration finished) (:restore-ns one)))
          (is (= 0 (:startup-ns one) (:restore-wait-ns one)))
          (is (nil? (:restore-ns two)))
          (is (empty? (:idle @pool)))
          (is (false? (.isAlive ^Process (:process worker))))))
      (finally (isolate/shutdown! pool)))))

(deftest restore-in-flight
  (let [pool (isolate/pool 1 2)
        input (checkpoint)
        ask (fn [checkpoint] (isolate/pooled-query! pool
                              (assoc checkpoint :allow-resample true :timed? true :observations {:n 4})))]
    (try
      (is (isolate/reserve! pool :history input))
      (let [first (ask input)]
        (is (= 14 (get-in first [:answer :plan])))
        (is (pos? (:restore-ns first)))
        (is (every? nat-int? (map first [:startup-ns :restore-wait-ns]))))
      (let [second (ask (assoc-in input [:origin 1 :n] 40))]
        (is (= 44 (get-in second [:answer :plan])))
        (is (false? (get-in second [:answer :reused]))))
      (finally (isolate/shutdown! pool)))))

(deftest obsolete-restoration-does-not-gate-revisions
  (doseq [change [#(assoc % :plan "another") #(assoc % :prior [:different])
                  #(assoc-in % [:origin 1 :n] 0) #(assoc % :revision true)]]
    (let [pool (isolate/pool 1 2)
          input (checkpoint)
          pending (promise) gate (promise)
          launch (atom 0)]
      (with-redefs [isolate/open! (fn [& _] {:id (swap! launch inc)})
                    isolate/query! (fn [worker request]
                                     (if (:restore-only request)
                                       (do (deliver pending request) @gate)
                                       {:id (:id worker)}))]
        (try
          (is (isolate/reserve! pool :history input))
          (is (= (assoc input :restore-only true) (deref pending 3000 :timeout)))
          (let [job (get-in (ffirst (:idle @pool)) [:restoring :job])
                query (future (isolate/pooled-query! pool (change input)))]
            (is (= {:answer {:id 2} :use 1} (deref query 3000 :timeout)))
            (is (future-cancelled? job)))
          (finally (deliver gate nil) (isolate/shutdown! pool)))))))

(deftest abandoned-restoration
  (let [pool (isolate/pool 1 2)]
    (is (isolate/reserve! pool :history (checkpoint)))
    (let [worker (ffirst (:idle @pool))]
      (isolate/shutdown! pool)
      (is (false? (.isAlive ^Process (:process worker))))
      (is (realized? (get-in worker [:restoring :job]))))))

(deftest failed-preparation-is-disposable
  (let [pool (isolate/pool 1 2)
        input (checkpoint)
        opened (atom 0)
        jobs (atom [])]
    (with-redefs [isolate/open! (fn [& _] {:id (swap! opened inc)})
                  isolate/query! (fn [worker request]
                                   (swap! jobs conj [(:id worker) (boolean (:restore-only request))])
                                   (if (:restore-only request)
                                     {:error "Rejected preparation"}
                                     {:plan 21}))]
      (try
        (is (isolate/reserve! pool :history input))
        (is (nil? (deref (get-in (ffirst (:idle @pool)) [:restoring :job]) 3000 :timeout)))
        (is (= {:answer {:plan 21} :use 1}
               (isolate/pooled-query! pool (assoc input :observations {:n 11}))))
        (is (= [[1 true] [2 false]] @jobs))
        (finally (isolate/shutdown! pool))))))

(deftest private-history-stays-out-of-the-meter
  (let [input (checkpoint)
        sample {:source "(define accepted 0)" :origin (:origin input)}
        rt {:prepared {:author ""} :author (atom {:callback sample})}
        workers (isolate/pool 1 2)
        grant {:status "scheduled" :issued [{:request [11 "worker"]}] :remaining 3}
        event (atom nil)
        received (atom nil)]
    (with-redefs [isolate/reserve! (fn [_ mode checkpoint]
                                     (reset! received [mode checkpoint]) true)]
      (is (= :restoring
             (#'bridge/renew! (fn [e] (reset! event e)
                                {:prepare-allocation true :restore-allocation true})
               {:rt rt :workers workers} grant)))
      (is (= {:renewal {:status "scheduled" :issued 1 :remaining 3 :history 2}} @event))
      (is (= [:history (allocation/declaration-input (:prepared rt) sample)] @received)))))
