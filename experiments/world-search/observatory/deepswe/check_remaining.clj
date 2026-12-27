;; Feed the same prefix of one recorded case through the real solve port.
;; The recorded times are inputs, not sleeps. No model or task checkout.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-pool :as pool]
         '[observatory.allocation-trace :as trace] '[observatory.isolate :as iso]
         '[observatory.solve-port :as port] '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))

(defn scenario [prepared config events mode]
  (let [provider (pool/open 4)
        compiler (iso/pool 1 8)
        calls (atom {})
        inputs (atom [])
        solver (port/open! {:prepared prepared :roles ["architect" "left" "right" "tool" "late"]
                            :capacity 4 :remaining 6 :provider provider
                            :query! (fn [q]
                                      (swap! inputs conj (:observations q))
                                      (:answer (iso/pooled-query! compiler q)))
                            :invoke (fn [call _] @(get @calls (:lease call)))})
        rt (:rt solver)
        pending #(count @(:requests provider))
        prefix (take-while #(not= "exhausted" (get-in % [:decision :status])) events)
        expired (nth events (count prefix))
        command (fn [e]
                  (let [source (:source e)
                        body (if (and (= mode "keep") (= "architect" (:role e)))
                               (str (str/replace source "(define plan " "(define prior-team ")
                                    "\n" (slurp (io/resource "observatory/deepswe/at_limit.lain")))
                               source)]
                    (assoc (select-keys e [:ready :observations :protected :withdrawn])
                           :source (when body [(:library config) body]))))
        finish (fn [lease status]
                 (let [done (get @calls lease)]
                   (assert done)
                   (deliver done {:kind :reply :finish-reason "stop" :text "recorded"})
                   (let [thread (get @(:threads rt) lease)]
                     (.join ^Thread thread 5000)
                     (assert (not (.isAlive ^Thread thread))))
                   (let [receipt (:ready (port/poll! solver))]
                     (assert (= [[lease status]] (mapv (juxt :lease :status) receipt)) receipt)
                     (assert (= (= "accepted" status) (contains? (first receipt) :result)))
                     (swap! calls dissoc lease)
                     (assert (= (count @calls) (pending))))))]
    (try
      (doseq [{:keys [kind decision lease] :as event} prefix]
        (case kind
          "order"
          (let [out (port/schedule! solver (command event))
                keys [:status :observations :offer :remaining :cancel :issued :brief :alarm
                      :await-idle :from-sample :idle :wake-ms]]
            (println mode :prefix (:status out) (:remaining out) (:issued out) (:error out))
            (flush)
            (assert (= (select-keys decision keys) (select-keys out keys))
                    (remove #(= (% decision) (% out)) keys))
            (doseq [{:keys [request]} (:issued out)]
              (assert (not (contains? @calls request)))
              (swap! calls assoc request (promise))
              (port/start! solver request {:id (str request) :lease request})))
          "timer"
          (do (reset! (:wake-at rt) (dec (System/nanoTime)))
              (assert (= (select-keys event [:turn :delay]) (:alarm (port/poll! solver)))))
          "model_reply" (finish lease "accepted")
          nil))
      (assert (and (= 2 (pending)) (= 6 (count @inputs))
                   (= "timer" (:kind (last (get-in expired [:observations :timeline]))))
                   (= "exhausted" (get-in expired [:decision :status]))))
      (let [out (port/schedule! solver (command expired))
            running (get-in out [:observations :roster :running])
            by-role (into {} (map (juxt second identity)) (keys @calls))
            drop? (= "expire" mode)]
        (println mode :review (select-keys out [:status :issued :cancel :remaining :idle :offer :error]))
        (flush)
        (assert (and (= "scheduled" (:status out)) (zero? (:remaining out))
                     (zero? (get-in out [:observations :remaining])) (= 7 (count @inputs))
                     (= #{"late" "tool"} (set running)) (= 2 (pending)) (= 2 (:idle out))
                     (empty? (:issued out)) (empty? (get-in @(:board rt) [:offer :credits]))
                     (= (:timeline (:observations expired)) (:timeline (last @inputs)))
                     (= (if drop? [(by-role "late")] []) (:cancel out))))
        (finish (by-role "tool") "accepted")
        (assert (= 1 (pending)))
        ;; A draining request occupies its slot but cannot be re-granted.
        (when drop?
          (assert (= {:status "exhausted" :remaining 0} (port/schedule! solver (command expired))))
          (assert (= 1 (pending))))
        (finish (by-role "late") (if drop? "retired" "accepted"))
        (assert (= {:status "exhausted" :remaining 0} (port/schedule! solver (command expired))))
        (let [ledger (port/events! solver)
              rebuilt (trace/replay prepared ledger)]
          (assert (and (= 7 (count @inputs)) (empty? (:busy rebuilt)) (empty? (:draining rebuilt))
                       (= 0 (:remaining rebuilt) (pending)) (= 4 (:idle (last ledger)))
                       (= 6 (count (mapcat :issued ledger)))))
          (println mode :replayed (count ledger) :grants 6 :accepted (if drop? 5 6)
                   :retired (if drop? 1 0) :idle 4)))
      (finally
        (doseq [p (vals @calls)] (deliver p {:kind :reply :finish-reason "stop"}))
        (port/close! solver)
        (iso/shutdown! compiler)))))

(try
  (let [[config-file history & modes] *command-line-args*
        config (parsed (slurp config-file))
        events (mapv parsed (str/split-lines (slurp history)))
        prepared (a/prepare (search/prepare))]
    (assert (and (seq modes) (every? #{"expire" "keep"} modes)))
    (doseq [mode modes] (scenario prepared config events mode)))
  (finally (shutdown-agents)))
