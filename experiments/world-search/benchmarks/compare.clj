(ns benchmarks.compare
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [examples.lain.amb.learning-checkpoint-benchmark :as bench]
            [examples.lain.amb.solver-lain :as reference]
            [examples.lain.amb.solver-operator :as solver]
            [examples.lain.amb.solver-strategy :as strategy]
            [search.adapter :as search]))

(defn stock [fixture]
  (let [program (bench/program (:expr fixture) (cases/domain fixture))
        compiled (reference/compile-source program)
        base (:network (reference/prepare compiled))
        question (bench/question-of base)
        policy (strategy/select :repair)]
    {:base base :question question
     :run (fn []
            (let [observed (volatile! nil)
                  output (binding [solver/*observe-solve* #(vreset! observed (:result %))]
                           (bench/select-and-run compiled base policy))]
              {:network (:network output)
               :result (assoc @observed :answers (:answers output))}))}))

(defn compare-case [library fixture repetitions]
  (let [expected (cases/oracle fixture)
        arms [[:stock (stock fixture)]
              [:lain (measure/additive (search/question library (cases/source fixture)))]]]
    (doseq [trial (range -1 repetitions)
            [arm prepared] (if (odd? trial) (reverse arms) arms)]
      (let [{:keys [metrics result]} (measure/sample prepared)
            {:keys [status answers knowledge logical-nogoods recoveries]} result]
        (assert (= expected (vec (sort answers))) (str (:case fixture) " " arm " " answers))
        (if (= arm :stock)
          (do (assert (= :completed status))
              (assert (and (set? logical-nogoods)
                           (bench/sound-nogoods? (:question prepared) logical-nogoods expected))))
          (do (assert (= (if (seq expected) :completed :unsatisfiable) status))
              (assert (cases/sound? result expected))
              (assert (zero? (:withdrawals metrics)))
              (assert (= recoveries (:ddb-calls metrics)))
              (when (= :multiple (:case fixture)) (assert (pos? (:multi-repairs metrics))))))
        (prn (merge {:case (:case fixture) :arm arm :trial trial :answers (count answers)
                     :nogoods (count (or knowledge logical-nogoods))}
                    metrics (select-keys result [:tells :jumps :pruned :resolutions])))
        (flush)))))

(defn -main [& [n]]
  (let [library (search/prepare)]
    (doseq [fixture cases/cases]
      (compare-case library fixture (parse-long (or n "3")))))
  (shutdown-agents))
