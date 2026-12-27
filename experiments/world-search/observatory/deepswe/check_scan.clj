;; Run with an installed("open") JSON file. All callbacks are local.
(require '[clojure.data.json :as json]
         '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[observatory.allocation-trace :as ledger]
         '[observatory.isolate :as iso]
         '[observatory.trace :as trace]
         '[search.adapter :as search])

(def cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
(def roles ["north" "west" "east" "south"])
(defn facts [ids]
  {:roster {:authors roles :goals roles :repair [] :done []}
   :timeline (mapv (fn [id] {:id id :ms id :kind "signal-go" :source "north"}) ids)})
(defn source [body] (str (:library cfg) "\n" body))

;; An increment depends on the number of fresh events, not the number
;; of resumes. A duplicate update or an unopened view changes the grants.
(def counter
  "(define advance-count (network [s rows b] (+ s (data:count rows))))
   (define pick-workers (network [s b] (data:take (portfolio:ready b) s)))
   (define plan (plan:scan 1 advance-count pick-workers))")

(defn accepted [prepared]
  (let [tape (trace/journal nil nil)
        runtime (rt/open! prepared {:roles roles :capacity 4 :remaining 24} :role tape)
        pool (iso/pool 1 4)
        decide
        (fn [ids ready expected size repeat? stale?]
          (rt/observe! runtime ready [])
          (let [prior @(:author runtime)
                observed (update (facts ids) :roster assoc :ready ready :withdrawn [] :running [])
                sample (rt/sample runtime (when-not (:callback prior) (source counter)) observed)
                reply (a/propose! prepared pool sample)]
            (assert (= expected (get-in reply [:plan :credits])) reply)
            (when stale?
              (assert (= "stale" (:status (rt/submit! runtime sample (update reply :version inc)))))
              (assert (= prior @(:author runtime)))
              (assert (and (empty? @(:threads runtime)) (empty? (:busy @(:board runtime))))))
            ;; A stale result cannot advance the accepted cursor. Recompute
            ;; an entirely different next board after this call returns.
            (when-not stale?
              (let [r (rt/submit! runtime sample reply)
                    history (get-in @(:author runtime) [:callback :origin])]
                (assert (= ["scheduled" expected] [(:status r) (mapv :role (:issued r))]) r)
                (assert (= (count history) size))
                (assert (= (boolean (:resample reply)) repeat?))
                (let [arrived (repeatedly (count expected) #(rt/receive! runtime 5000))]
                  (assert (every? #(= "accepted" (:status %)) arrived))
                  (assert (= (set (map :value arrived)) (set expected))))))
            (println :ids ids :warm (:reused reply) :stale stale? :credits expected
                     :history (count (get-in @(:author runtime) [:callback :origin])))
            (flush)
            (:reused reply)))]
    (try
      (decide [1] roles ["north"] 1 false false)
      (decide [1 2 3] roles ["north" "west" "east"] 1 false true)
      (decide [1 2] roles ["north" "west"] 2 false false)
      (decide [2] (vec (reverse roles)) ["south" "east"] 2 true false)
      (assert (false? (decide [1 2 3] roles ["north" "west" "east"] 3 false false)))
      (decide [1 2] roles ["north" "west" "east"] 3 true false)
      (decide [2 3 4] roles roles 4 false false)
      (let [events @(:events tape)
            board (ledger/replay prepared events)]
        (assert (and (= 9 (:remaining board)) (empty? (:busy board))
                     (= 1 (count (filter #(= "stale" (:action %)) events)))))
        (println "PASS cursor, new boards, stale rejection and" (count events) "lease events"))
      (finally
        (try (assert (= "closed" (:status (rt/close! runtime))))
             (finally (iso/shutdown! pool)))))))

;; Composing a scan under a transfer must not consume the trigger again.
(def transferred
  "(define on-go (plan:seen (data:record :kind \"signal-go\")))
   (define count-fresh (network [s rows b] (+ s (data:count rows))))
   (define focus (network [s b] (data:take (portfolio:ready b) s)))
   (define target (plan:scan 1 count-fresh focus))
   (define plan (plan:route (plan:dispatch (data:vector \"west\"))
                  (plan:when on-go (plan:always target) (plan:always :stay))))")
(defn check-transfer [prepared]
  (let [pool (iso/pool 1 4)]
    (try
      (reduce
        (fn [author [ids n size]]
          (let [facts (-> (facts ids) (assoc :capacity 4 :remaining 20 :busy 0)
                          (update :roster assoc :running [] :withdrawn [] :ready roles))
                sample (merge (or (:callback author) {:source (source transferred)})
                              {:version 1 :observations facts})
                reply (a/propose! prepared pool sample)
                next-author (rt/next-author author sample reply)]
            (assert (= (if (zero? n) ["west"] (vec (take n roles))) (get-in reply [:plan :credits])) reply)
            (assert (= size (count (get-in next-author [:callback :origin]))))
            (println :transfer ids :warm (:reused reply) :credits (get-in reply [:plan :credits]))
            (flush)
            next-author))
        {} [[[1] 0 1] [[1 2] 1 2] [[1 2] 1 2] [[1 2 3 4] 3 3] [[1 2 3 4] 3 3] [[4 5] 4 4]])
      (println "PASS nested transfer and batch update")
      (finally (iso/shutdown! pool)))))

(try
  (let [prepared (a/prepare (search/prepare))]
    (accepted prepared)
    (check-transfer prepared))
  (finally (shutdown-agents)))
