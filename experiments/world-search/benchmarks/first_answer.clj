(ns benchmarks.first-answer
  "Run in an isolated single-thread JVM. The repair adapter disables the
   enumeration observer that would otherwise block the first answer."
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [clojure.string :as str]
            [examples.lain.amb.enumeration-data :as data]
            [examples.lain.amb.learning-checkpoint-benchmark :as bench]
            [examples.lain.amb.repair-enumeration :as repair]
            [examples.lain.amb.solver-lain :as reference]
            [examples.lain.amb.solver-operator :as solver]
            [examples.lain.amb.solver-strategy :as strategy]
            [propagators.experimental.amb.observation :as obs]
            [propagators.runner :as runner]
            [search.adapter :as search]))

(def first-repair
  (reify strategy/ConstraintSolver
    (solve-question [_ q _]
      (let [{:keys [network tasks enumeration-cells]} (repair/extend-question q)
            done (with-redefs [repair/collectable-answer (constantly nil)]
                   (runner/completed-network (runner/run-network tasks network)))
            tuple (:tuple (repair/collectable-answer done q enumeration-cells))
            action (:action (obs/cell-base done (:repairs enumeration-cells)))]
        (assert (if tuple (= :idle action) (= :unsatisfiable action)) [action tuple])
        {:status :completed :answers (if tuple [tuple] [])
         :logical-nogoods (data/retained-set done (:logical enumeration-cells))}))))

(defn stock [fixture]
  (let [compiled (reference/compile-source (bench/program (:expr fixture) (cases/domain fixture)))
        base (:network (reference/prepare compiled))]
    {:base base :question (bench/question-of base)
     :run (fn []
            (let [seen (volatile! nil)
                  output (binding [solver/*observe-solve* #(vreset! seen (:result %))]
                           (bench/select-and-run compiled base first-repair))]
              {:network (:network output) :result (assoc @seen :answers (:answers output))}))}))

(defn source [fixture]
  (str (apply str (for [x ["a" "b" "c"]]
                    (str "(domain " x " (list " (str/join " " (cases/domain fixture)) ")) ")))
       "(choose a) (require " (:expr fixture) ")"))

(defn check [fixture arm result]
  (let [expected (cases/oracle fixture) answers (:answers result)]
    (assert (if (seq expected)
              (and (= 1 (count answers)) (some #{(first answers)} expected))
              (= [] answers)) [(:case fixture) answers])
    (if-let [q (:question arm)]
      (assert (bench/sound-nogoods? q (:logical-nogoods result) expected))
      (do (assert (= (:status result) (if (seq expected) :satisfied :unsatisfiable)))
          (assert (cases/sound? result expected))))))

(defn -main [& [n]]
  (let [lib (search/prepare)]
    (doseq [fixture (reverse cases/cases)
            :let [arms [[:repair (stock fixture)]
                        [:world (measure/additive (search/question lib (source fixture)))]]]
            trial (range -1 (parse-long (or n "3")))
            [label arm] (if (odd? trial) (reverse arms) arms)]
      (let [{:keys [metrics result]} (measure/sample arm)]
        (check fixture arm result)
        (prn (merge {:case (:case fixture) :arm label :trial trial} metrics
                    (select-keys result [:answers :tells :jumps :pruned :resolutions])))
        (flush))))
  (shutdown-agents))
