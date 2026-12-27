(ns observatory.coverage-test
  (:require [clojure.test :refer [deftest is]]
            [observatory.allocated-team :as team]
            [observatory.pending-test :as pending]))

(deftest matching-evidence-only
  (let [check {:event 7 :goals ["input" "result"] :authors ["direct" "derive"]
               :turns [3 5] :pass true}
        claim {:basis 7 :goal "input" :role "direct" :turn 3}
        accept? #(team/supported-claims? [check (assoc check :event 9 :pass false)] %)]
    (is (accept? [claim]))
    (is (accept? [claim {:basis 7 :goal "result" :role "derive" :turn 5}]))
    (doseq [xs [[] [claim claim] [(assoc claim :goal "result")] [(assoc claim :turn 5)]
                [(assoc claim :role "other")] [(assoc claim :basis 8)] [(assoc claim :basis 9)]]]
      (is (false? (accept? xs)) (pr-str xs)))))

(deftest success-while-peer-repairs (pending/exercise! true true))
(deftest failure-while-peer-repairs (pending/exercise! false true))
