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

(def chain (delay (slurp (io/resource "examples/hypotheses.lain"))))

(deftest premise-closures-in-a-chain
  (let [rows (for [[a f] [['plus-one inc] ['plus-ten #(+ 10 %)]]
                   [b g] [['double #(* 2 %)] ['triple #(* 3 %)]]
                   [c h] [['minus-one dec] ['minus-four #(- % 4)]]]
               [{ 'a a 'b b 'c c} (h (g (f 5)))])]
    (doseq [target [41 99]]
      (let [source (.replace ^String @chain "41" (str target))
            {:keys [answers conflicts status]} (solve source)]
        (is (= (if (= target 41) :completed :unsatisfiable) status))
        (is (= (vec (for [[choices n] rows :when (= target n)]
                      (mapv choices '[a b c]))) answers))
        (is (= (set (for [[choices n] rows :when (not= n target)]
                      {:requirement (str "(= (c (b (a 5))) " target ")")
                       :result false :operands [n target] :premises choices}))
               (set conflicts)))
        (is (= (- 8 (count answers)) (count conflicts)))))))

(deftest only-supporting-premises-explain-a-failure
  (let [source " (hypotheses
                  (define a ((hypo-net 'one) [x] (+ x 1)))
                  (define a ((hypo-net 'two) [x] (+ x 2)))
                  (define unused ((hypo-net 'red) [x] x))
                  (define unused ((hypo-net 'blue) [x] x))
                  (require (= (a 0) 2)) (solve ddb a unused))"
        result (solve source)]
    (is (= '[[two red] [two blue]] (:answers result)))
    (is (= [{:requirement "(= (a 0) 2)" :result false :operands [1 2]
             :premises '{a one}}] (:conflicts result)))
    (is (pos? (:jumps result)))))

(deftest supported-closure-requires-its-own-current-premise
  (let [query (fn [epoch]
                (format "(let-cell [choice]
                           (domain choice (list 'one))
                           (define step (premise-closure (network [x] (+ x 1)) 'one %s))
                           (require (= (ddb:project (step 5) choice) 6))
                           (solve ddb choice))" epoch))]
    (is (= '[[one]] (:answers (solve (query 1)))))
    (is (= :pending (:status (solve (query 2)))))))

(deftest invalid-hypotheses
  (doseq [ctor ["((hypo-net x) [z] z)" "((hypo-net 'p) [x x] x)"]]
    (is (thrown? clojure.lang.ExceptionInfo
                 (search/expand (str "(hypotheses (define n " ctor ") (require true) (solve ddb n))")))))
  (doseq [candidate ["((hypo-net 'p) [x] x)" "((hypo-net 'q) [x y] x)"]]
    (is (thrown? clojure.lang.ExceptionInfo
                 (search/expand (str "(hypotheses (define n ((hypo-net 'p) [x] x))"
                                     "(define n " candidate ") (require true) (solve ddb n))"))))))
