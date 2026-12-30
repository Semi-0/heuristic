(ns benchmarks.profile.current
  "First-witness profiling on the current World Search classpath."
  (:require [benchmarks.cases :as cases]
            [benchmarks.first-answer :as first-answer]
            [benchmarks.measure :as measure]
            [benchmarks.profile.costs :as costs]
            [benchmarks.profile.stacks :as stacks]
            [propagators.compiler-2.session :as session]
            [search.adapter :as search]
            [world.primitives :as world]))

(defn -main [& _]
  (let [steps (conj (remove #{'propose} costs/steps) 'search:satisfied)
        calls (volatile! 0)
        rows (costs/counters (conj steps :local))
        add world/extend
        lib (search/prepare)
        names (into {} (for [sym steps]
                         [(:compiler-2/declaration-id (session/binding-value lib sym)) sym]))]
    (doseq [f [(last cases/cases) (first cases/cases)]]
      (let [arm (measure/additive (search/question lib (first-answer/source f)))]
        ;; situation:child looks up world/extend at execution time.
        (with-redefs [world/extend #(costs/timed calls rows :world add %1 %2)]
          (costs/profile f calls rows names arm first-answer/check 3))
        (prn {:case (:case f) :samples (stacks/record f arm first-answer/check)})
        (flush))))
  (shutdown-agents))
