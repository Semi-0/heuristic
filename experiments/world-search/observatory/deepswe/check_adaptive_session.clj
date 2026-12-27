;; Real continuation, lease and provider pool. All replies are local promises.
(require '[clojure.java.io :as io] '[clojure.data.json :as json]
         '[observatory.allocation :as a] '[observatory.allocation-pool :as pool]
         '[observatory.allocation-trace :as trace] '[observatory.isolate :as iso]
         '[observatory.solve-port :as port] '[search.adapter :as search])
(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      program #(str (:library config) "\n" %)
      original (program (:initial config))
      serial (program "(define choose (portfolio:front 1))
                       (define accepted (choose strategy:observations))
                       (define wake-on (data:vector))
                       (define on-wake (portfolio:repeat choose))")
      roles ["left" "right" "tool" "late"]
      provider (pool/open 4)
      compiler (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      pending (atom {})
      solver (port/open! {:prepared prepared :roles (into ["architect"] roles)
                          :query! #(:answer (iso/pooled-query! compiler %))
                          :capacity 4 :remaining 12 :provider provider
                          :invoke (fn [call _] @(get @pending (:id call)))})
      base {:calls-free 12 :tokens-free 1000000 :tokens-spent 0 :tokens-held 0
            :refutations 0 :rejected 0 :revisions 0
            :roster {:authors roles :goals (vec (repeat 4 "candidate")) :done [] :repair []}}
      next-board (fn [facts] (assoc facts :calls-free (:remaining @(:board (:rt solver)))))
      order (fn [label ready facts source expected]
              (let [decision (port/schedule! solver {:ready ready :source source
                                                      :observations (next-board facts)})
                    issued (mapv :role (:issued decision))]
                (println label (:status decision) issued "idle" (:idle decision) (:error decision)) (flush)
                (assert (= expected issued))
                (assert (= (if (= label :rejected) "invalid" "scheduled") (:status decision)))
                (assert (empty? (:cancel decision)))
                (doseq [{:keys [request role]} (:issued decision)]
                  (assert (not (contains? @pending role)))
                  (swap! pending assoc role (promise))
                  (port/start! solver request {:id role}))
                (assert (= (count @pending) (count @(:requests provider))))))
      finish (fn [role]
               (deliver (get @pending role) {:kind :reply :finish-reason "stop" :text "observed"})
               (let [ready (loop [n 0]
                             (let [r (:ready (port/poll! solver))]
                               (cond (seq r) r
                                     (< n 500) (do (Thread/sleep 10) (recur (inc n)))
                                     :else (throw (ex-info "Missing receipt" {:role role})))))]
                 (assert (= [[role "accepted"]] (mapv (juxt :id :status) ready)))
                 (swap! pending dissoc role)
                 (assert (= (count @pending) (count @(:requests provider))))))
      rejected (assoc base :rejected 1)]
  (try
    (order :first roles base original ["left"])
    (order :author ["architect"] base nil ["architect"])
    (finish "architect")
    (order :rejected (subvec roles 1) base "" [])
    (order :no-repeat ["architect"] rejected nil [])
    (assert (= #{"left"} (set (keys @pending))))
    (finish "left")
    (order :hedge roles rejected nil ["left" "right"])
    (finish "right")
    (order :repair ["right" "tool" "late"] (assoc rejected :refutations 1) nil ["right" "tool"])
    (finish "tool")
    (order :revision ["tool" "late"] rejected serial [])
    (finish "right")
    (order :drain ["right" "tool" "late"] rejected nil [])
    (finish "left")
    (order :reassign ["late" "left"] rejected nil ["late"])
    (finish "late")
    (let [ledger (port/events! solver)
          replay (trace/replay prepared ledger)]
      (assert (and (empty? (:busy replay)) (= 4 (:idle (last ledger)))
                   (empty? @(:requests provider)) (= 5 (:remaining replay))))
      (println "Replayed" (count ledger) "events, 7 grants, 4 idle, no outstanding requests"))
    (finally
      (doseq [p (vals @pending)] (deliver p {:kind :reply :finish-reason "stop"}))
      (port/close! solver)
      (iso/shutdown! compiler)
      (shutdown-agents))))
