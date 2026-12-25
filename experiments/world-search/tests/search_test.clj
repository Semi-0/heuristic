(ns tests.search-test
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [clojure.java.io :as io]
            [clojure.test :refer [deftest is testing]]
            [propagators.compiler-2.session :as session]
            [propagators.ids :as ids]
            [propagators.network :as net]
            [search.adapter :as search]
            [world.primitives :as world]))

(def library (delay (search/prepare)))
(defn solve [text] (search/run (search/question @library text)))

(deftest complete-enumeration
  (doseq [{label :case :as fixture} cases/cases]
    (testing (name label)
      (let [text (if (= label :pythagorean)
                   (slurp (io/resource "examples/pythagorean.lain"))
                   (cases/source fixture))
            s (search/question @library text)
            base (session/network s)
            {:keys [metrics result]}
            (measure/sample (measure/additive s))
            expected (cases/oracle fixture)
            {:keys [answers knowledge recoveries outputs]} result]
        (is (= expected (vec (sort answers))))
        (is (= (if (seq expected) :completed :unsatisfiable) (:status result)))
        (is (cases/sound? result expected))
        (is (zero? (:withdrawals metrics)))
        (is (= recoveries (:ddb-calls metrics)))
        (is (every? #(= :pending (:status (world/observe (world/current s) %))) outputs))
        (is (identical? base (session/network s)))
        (is (not-any? #(or (instance? world.primitives.World %) (net/net? %))
                      (tree-seq coll? seq result)))
        (case label
          :consistent (do (is (zero? (:conflicts metrics)))
                          (is (zero? (:ddb-calls metrics)))
                          (is (empty? knowledge)))
          :irrelevant (do (is (= #{(second outputs)} (set (mapcat keys (keys knowledge)))))
                          (is (pos? (:pruned result))) (is (pos? (:jumps result))))
          :multiple (is (pos? (:multi-repairs metrics)))
          :unsatisfiable (do (is (pos? (:resolutions result))) (is (= {{} #{}} knowledge)))
          :pythagorean (is (= [[3 4 5] [4 3 5]] answers))
          :disjunction (is (= 15 (count answers))))))))

(deftest directional-and-composable
  (let [r (solve (slurp (io/resource "examples/one.lain")))]
    (is (= [[1]] (:answers r)))
    (is (= 4 (:recoveries r)))
    (is (= #{2 3 4 5} (set (mapcat vals (keys (:knowledge r)))))))
  (is (= [[2]] (:answers
                (solve "(let-cell [a x]
                          (domain a (list 1 2)) (-> (* a 2) x)
                          (require (= x 4)) (solve ddb a))"))))
  (is (= [[2 1] [2 2]]
         (:answers (solve "(let-cell [a b]
           (define wrapper (network [conflict] (ddb conflict)))
           (domain a (range 1 2)) (domain b (range 1 2))
           (require (= b 2)) (solve wrapper b a))"))))
  (is (= [[2]] (:answers (solve "(let-cell [a b]
           (domain a (range 1 2)) (domain b (range 1 2))
           (require (= b 2)) (solve ddb b))")))))

(deftest failure-boundaries
  (doseq [[status text]
          [[:pending "(let-cell [a x] (domain a (list 1)) (require (= x a)) (solve ddb a))"]
           [:error "(let-cell [a] (domain a (list 1)) (require (= (/ a 0) 3)) (solve ddb a))"]
           [:error "(let-cell [a] (domain a (list 1)) (require 7) (solve ddb a))"]
           [:unsatisfiable "(let-cell [a] (domain a (list)) (require (= a 1)) (solve ddb a))"]]]
    (let [r (solve text)]
      (is (= status (:status r)))
      (is (empty? (:answers r)))
      (is (zero? (:recoveries r)))
      (when (#{:pending :error} status) (is (empty? (:knowledge r))))))
  (is (thrown? Exception (search/expand "(let-cell [a] (domain a (list 1)) (solve ddb a))")))
  (is (thrown? Exception (solve "(let-cell [a] (domain a (list 1 1)) (require true) (solve ddb a))"))))

(deftest external-versions
  (let [limit (ids/new-node-id)
        prior (ids/new-node-id)
        s (search/prepare {'limit limit 'prior prior})
        publish (fn [s v] (:session (session/advance s [(session/publication-input limit v)])))
        first-root (publish s 2)
        second-root (publish first-root 1)
        query "(let-cell [a] (domain a (range 1 2)) (require (= a limit)) (solve ddb a))"
        first-run (search/run (search/question first-root query))
        second-run (search/run (search/question second-root query))
        proof (first (vals (:knowledge first-run)))
        applicable? (fn [root]
                      (let [check (world/source root "check" "(applicable? (world:current) prior)")
                            loaded (:session (session/advance check [(session/cell-input prior proof)]))]
                        (world/base (world/result (world/start loaded) "check"))))]
    (is (= [[2]] (:answers first-run)))
    (is (= [[1]] (:answers second-run)))
    (is (= #{{:source limit :timestamp 1 :premises-status :active}} proof))
    (is (true? (applicable? first-root)))
    (is (false? (applicable? second-root)))))

(deftest empty-proof-and-multiple-goals
  (let [r (solve "(let-cell [a] (domain a (list 1 2)) (require false) (solve ddb a))")]
    (is (= :unsatisfiable (:status r)))
    (is (= {{} #{}} (:knowledge r)))
    (is (= 1 (:recoveries r))))
  (is (= [[2]] (:answers (solve "(let-cell [x] (domain x (list 1 2 3))
                          (require (> x 1)) (require (< x 3)) (solve ddb x))")))))
