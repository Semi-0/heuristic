(ns benchmarks.practical
  "Run once per classpath, with the original or composed solver."
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [search.adapter :as search]))

(defn- sample [s arm]
  (let [checkpoints (volatile! 0)
        futures (volatile! 0)
        observe
        (fn [event data]
          ;; Both solvers implement one sequential depth-first enumeration.
          ;; The old stack contains world handles. In the new one the only
          ;; checkpoints are the ancestry of the current situation.
          (if (= arm :original)
            (when (:stack data)
              (vswap! checkpoints max
                      (count (set (conj (mapv :parent (:stack data)) (:world data)))))
              (vswap! futures max (inc (count (:stack data)))))
            (when (= event :schedule)
              (let [[{:keys [state frames]}] (:ready data)]
                (assert (and (= 1 (count (:ready data))) (empty? (:waiting data))))
                (vswap! checkpoints max (count (take-while map? (iterate :parent (:situation state)))))
                (vswap! futures max (+ 1 (count frames) (count (:stack state))))))))
        prepared (measure/additive s)
        run (:run prepared)]
    (-> (measure/sample
         (assoc prepared :run
                (fn []
                  (let [notify search/*event*]
                    (binding [search/*event* (fn [k x] (observe k x) (notify k x))]
                      (run))))))
        (update :metrics assoc :peak-checkpoints @checkpoints :peak-continuations @futures))))

(defn -main [implementation & [n]]
  (let [library (search/prepare) arm (keyword implementation)]
    (doseq [fixture cases/cases
            :let [expected (cases/oracle fixture)
                  s (search/question library (cases/source fixture))]
            trial (range -1 (parse-long (or n "3")))]
      (let [{:keys [metrics result]} (sample s arm)]
        (assert (= expected (vec (sort (:answers result)))))
        (assert (= (if (seq expected) :completed :unsatisfiable) (:status result)))
        (assert (cases/sound? result expected))
        (assert (zero? (:withdrawals metrics)))
        (assert (= (:recoveries result) (:ddb-calls metrics)))
        (assert (pos? (:peak-checkpoints metrics)))
        (prn (merge {:case (:case fixture) :arm arm :trial trial :answers (count expected)}
                    (select-keys metrics [:ms :allocated-bytes :activations :withdrawals
                                          :ddb-calls :peak-checkpoints :peak-continuations])
                    (select-keys result [:tells :jumps :pruned :resolutions])))
        (flush))))
  (shutdown-agents))
