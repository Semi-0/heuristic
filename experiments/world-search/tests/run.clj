(ns tests.run
  (:require [clojure.test :as test]
            [tests.world-test]
            [tests.search-test]
            [tests.ddb-test]
            [tests.flow-test]))

(defn -main [& [scope]]
  (let [suites (case scope
                 "world" '[tests.world-test]
                 "search" '[tests.search-test]
                 "flow" '[tests.flow-test tests.ddb-test]
                 nil '[tests.world-test tests.search-test tests.flow-test tests.ddb-test])
        {:keys [fail error]} (apply test/run-tests suites)]
    (shutdown-agents)
    (when (pos? (+ fail error)) (System/exit 1))))
