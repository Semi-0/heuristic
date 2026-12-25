(ns benchmarks.profile.control
  "Compare the stock and Lain solvers with and without benchmark instrumentation."
  (:require [benchmarks.cases :as cases]
            [benchmarks.profile.common :as common]
            [search.adapter :as search]))

(defn- compare-fixture [library fixture]
  (let [{:keys [stock lain]} (common/arms library fixture)
        rows [[:stock stock false] [:lain lain false]
              [:stock-metered stock true] [:lain-metered lain true]]]
    (doseq [arm [stock lain]] (common/timed fixture arm false))
    (doseq [trial (range 3)
            [k arm metered?] (if (odd? trial) (reverse rows) rows)]
      (let [res (common/timed fixture arm metered?)]
        (when (= k :lain-metered) (assert (zero? (:withdrawals res))))
        (prn (assoc res :case (:case fixture) :trial trial :arm k))
        (flush)))))

(defn -main [& _]
  (let [library (search/prepare)]
    (doseq [fixture (reverse cases/cases)]
      (compare-fixture library fixture)))
  (shutdown-agents))
