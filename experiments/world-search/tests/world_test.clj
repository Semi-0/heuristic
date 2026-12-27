(ns tests.world-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [propagators.compiler-2.session :as session]
            [propagators.datastructures.layered-value :as datum]
            [propagators.ids :as ids]
            [propagators.network :as net]
            [world.program :as program]
            [world.primitives :as w]))

(def inputs {'a (ids/new-node-id) 'b (ids/new-node-id)})
(def prepared (delay (w/prepare inputs [])))
(defn evaluate [src]
  (w/result (w/start (w/source @prepared "case" src)) "case"))
(defn example [path] (w/base (evaluate (slurp (io/resource path)))))

(deftest scoped-sampling
  (let [base @prepared
        first-source "(define captured (world:current))
                      (define triple (network [x] (* 3 x)))"
        second-source "(define pending (triple a))"
        [s parent] (program/install base (session/environment base) "first.lain" first-source)
        [lib frame] (program/install s parent "second.lain" second-source)
        one (w/start-in lib frame)
        two (w/start-in lib frame)
        captured #(:value (w/observe % "captured"))
        root (captured one)
        action (w/tell "a" 4)
        child (w/extend root action)
        other (w/extend (captured two) (w/tell "a" 9))]
    (is (= {"first.lain" first-source "second.lain" second-source}
           (select-keys (session/source-files lib) ["first.lain" "second.lain"])))
    (is (= :pending (:status (w/observe root "captured"))))
    (is (= :pending (:status (w/observe two "pending"))))
    (is (= (w/cell-id one "pending") (w/cell-id root "pending")))
    (is (= [12 27] (mapv #(:value (w/observe % "pending")) [child other])))
    (is (= 36 (w/evaluate child "(triple pending)")))
    (is (= #{(inputs 'a)} (set (map :source (:evidence (w/observe child "pending"))))))
    (is (empty? (w/sources root)))
    (is (= [action] (w/diff root child)))
    (is (thrown? Exception (w/diff root other)))
    (is (thrown? Exception (w/extend root {:op :load :source "(define triple 0)"})))
    (is (thrown? Exception (w/start-in (w/checkpoint one) frame)))
    (is (thrown? Exception (w/start-in base frame)))
    (let [[masked shadow] (program/install lib frame "(define world:root 1)")]
      (is (thrown? Exception (w/start-in masked shadow))))))

(deftest one-declaration-with-independent-source-limits
  (let [base @prepared
        prefix "(define report (convert a))"
        body "(define convert (network [x] (* 3 x)))"
        pad (fn [s] (str s (apply str (repeat (- 32768 (count s)) " "))))
        decl (program/declaration [(pad prefix) (pad body)])
        [s frame file] (program/install base (session/environment base) "forms" decl)
        root (w/start-in s frame)
        child (w/extend root (w/tell "a" 14))]
    (is (= ["report" "convert"] (program/names decl)))
    (is (= (pad body) (get (session/source-files s) file)))
    (is (= 42 (:value (w/observe child "report"))))
    (is (= #{(inputs 'a)} (set (map :source (:evidence (w/observe child "report"))))))
    (is (= :pending (:status (w/observe root "report"))))
    (is (thrown? Exception (program/forms [prefix body])))
    (is (thrown? Exception (w/extend root {:op :load :source [prefix body]})))
    (doseq [xs [[prefix ""] [(str (pad prefix) " ") body] [prefix (str (pad body) " ")]
                [prefix] [prefix body body body] [prefix nil] ["(define x" "12)"]
                ["(load-lain \"outside.lain\")" body] [prefix "(load-primitive-environment foo)"]]]
      (is (thrown? Exception (program/declaration xs))))
    (is (thrown? Exception
          (program/install base (session/environment base)
            (program/declaration [prefix "(define report 16)"]))))))

(deftest persistent-branches
  (let [root (w/current (w/source @prepared "arithmetic" "(define sum (+ a b))"))
        a (inputs 'a)
        one (w/extend root (w/tell a 1))
        two (w/extend root (w/tell a 2))
        both (w/extend one (w/tell "b" 3))
        obs (w/observe both 'sum)]
    (is (= :pending (:status (w/observe root a))))
    (is (= [1 2 1] (mapv #(:value (w/observe % a)) [one two both])))
    (is (= :pending (:status (w/observe one 'sum))))
    (is (= 4 (:value obs)))
    (is (= (set (vals inputs)) (set (map :source (:evidence obs)))))
    (is (= (:evidence obs) (:versions obs)))
    (is (seq (:node/outputs (w/inspect root a))))
    (is (thrown? Exception (w/extend one (w/tell a 9))))
    (is (thrown? Exception (w/extend one {:op :rewrite})))
    (is (thrown? Exception (w/observe one (ids/new-node-id))))
    (is (= (w/lineage root) (:parent (w/lineage one))))))

(deftest disposable-support
  (let [root (w/current (w/source @prepared "arithmetic" "(define sum (+ a b))"))
        left (w/extend root (w/tell "a" 4))
        n (w/network left)
        before (count (net/net-env n))]
    (doseq [x (range 6)]
      (let [a (w/tell "b" x)
            y (w/once-value left a 'sum)
            z (w/observe (w/extend left a) 'sum)]
        (is (= (+ 4 x) (:value z) (w/base y)))
        (is (= (:evidence z) (datum/support-of y) (datum/layer-value y :premise-state)))))
    (is (= :pending (:status (w/observe left 'sum))))
    (is (identical? n (w/network left)))
    (is (= before (count (net/net-env (w/network left))))))
  (let [v (evaluate "(let-cell [x] (define y (* x x))
                       (world:once (world:current) (tell x 5) (cell:reference y)))")]
    (is (= 25 (w/base v)))
    (is (= 1 (count (datum/support-of v))))))

(deftest lexical-shadow-and-history
  (let [parent (w/extend (w/current @prepared) (w/tell "a" 3))
        shadow (w/extend parent {:op :forget :name "a"})
        child (w/extend shadow (w/tell "a" 8))]
    (is (= :pending (:status (w/observe shadow "a"))))
    (is (= 8 (:value (w/observe child "a"))))
    (is (= 3 (:value (w/observe child (inputs 'a)))))
    (is (= 3 (:value (w/observe parent "a")))))
  (let [[history ancestors siblings]
        (w/base (evaluate "(let-cell [x]
           (define root (world:current))
           (define children (world:alternatives root (data:vector (tell x 1) (tell x 2))))
           (define fork (world:run (world:spawn (data:first children))))
           (data:vector (world:release fork) (world:ancestors fork)
                        (world:neighbors (data:first children))))"))]
    (is (= :spawn (get-in history [:action :op])))
    (is (= 2 (count ancestors)))
    (is (= (first ancestors) (:parent history)))
    (is (= (:parent siblings) (second ancestors)))
    (is (not-any? #(or (instance? world.primitives.World %)
                       (satisfies? session/CompilerSession %) (net/net? %))
                  (tree-seq coll? seq history)))))

(deftest lain-composition
  (let [[root right sum] (example "examples/arithmetic.lain")]
    (is (= :pending (:status root)))
    (is (= 2 (:value right)))
    (is (= 4 (:value sum))))
  (let [[ab ba again path1 path2 replayed prior occupied open]
        (example "examples/situation.lain")]
    (is (= ab ba again))
    (is (= 5 (:value again)))
    (is (not= path1 path2))
    (is (= path1 replayed))
    (is (= prior (first path1)))
    (is (false? occupied))
    (is (true? open))))

(deftest direct-targets
  (let [obs (w/base (evaluate "(let-cell [x] (define y (+ x 2))
                                (world:observe (world:extend (world:current) (tell x 1)) y))"))]
    (is (= 3 (:value obs))))
  (is (= 9 (w/base (evaluate "(let-cell [x] (define y (* x x))
                               (world:once (world:current) (tell x 3) y))"))))
  (let [root (w/current @prepared)]
    (is (thrown? Exception (w/once-value root (w/tell "a" 1) 'world:trial)))
    (is (thrown? Exception (w/extend root {:op :spawn :hidden root})))))

(deftest action-and-release-boundaries
  (let [s (w/start (w/source @prepared "sample" "(world:current)"))]
    (is (thrown? Exception (w/start s))))
  (is (false? (w/base (evaluate "(possible? (initial-situation (world:current))
                                   (data:record :op :forget :name \"absent\"))"))))
  (is (true? (w/base (evaluate "(possible? (initial-situation (world:current))
                                  (data:record :op :spawn))")))))
