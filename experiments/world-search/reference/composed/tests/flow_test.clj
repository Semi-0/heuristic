(ns tests.flow-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is testing]]
            [search.adapter :as search]
            [search.flow :as flow]
            [search.proof :as proof]
            [world.primitives :as world]
            [world.situations :as sit]))

(def library (delay (search/prepare)))
(defn evaluate [src]
  (world/base (world/result (world/start (world/source @library "flow" src)) "flow")))

(defn run-plan [expression]
  (evaluate
   (str "(let-cell [x y]
           (define root (initial-situation (world:current)))
           (define plus (network [s] (flow:return s (+ (data:get s :value) 1))))
           (define twice (network [s] (flow:return s (* (data:get s :value) 2))))
           (define one (network [s] (flow:return s 1)))
           (define two (network [s] (flow:return s 2)))
           (define wait (network [s] (flow:await s (cell:reference x) flow:id)))
           (flow:run root " expression "))")))

(defn values [m] (mapv :value (:answers m)))

(deftest closure-and-laws
  (doseq [[k expected] [["(then flow:id one)" [1]]
                        ["(then one flow:id)" [1]]
                        ["(then (then one plus) twice)" [4]]
                        ["(then one (then plus twice))" [4]]
                        ["(then one (then twice plus))" [3]]
                        ["(then (either one two) twice)" [2 4]]
                        ["(both (either one two) (either two one))"
                         [[1 2] [2 2] [1 1] [2 1]]]
                        ["(recover (both (then one plus) two) one)" [[2 2]]]]]
    (testing k
      (let [m (run-plan k)]
        (is (= :completed (:status m)))
        (is (= expected (values m)))
        (is (empty? (:joins m)))))))

(deftest fifo-and-suspension
  (let [plan "(either (then two plus) (either two wait))"
        a (run-plan plan)
        b (run-plan plan)
        request (first (flow/requests a))
        receipt (assoc request :value 9)
        resumed (flow/resume a receipt)
        child (get-in resumed [:ready 0 :state :situation])]
    (is (= [2 3] (values a) (values b)))
    (is (= :suspended (:status a)))
    (is (= (:steps a) (:steps b)))
    (is (= a (flow/step a (fn [& _] (throw (Exception.))))))
    (is (= :running (:status resumed)))
    (is (= 9 (:value (world/observe (:world child) (:cell request)))))
    (is (= :pending (:status (world/observe (:world (:parent child)) (:cell request)))))
    (is (empty? (flow/requests resumed)))
    (is (thrown? Exception (flow/resume resumed receipt)))
    (is (thrown? Exception (flow/resume b receipt)))
    (is (thrown? Exception (flow/resume a (assoc receipt :checkpoint (random-uuid)))))
    (is (thrown? Exception (flow/resume a (assoc receipt :cell "somewhere")))))
  (let [m (run-plan "(both (then one twice) wait)")]
    (is (= :suspended (:status m)))
    (is (empty? (:answers m)))
    (is (= [2] (mapv :value (:left (first (vals (:joins m)))))))))

(deftest joined-suffixes
  (let [[s left right joined observations]
        (evaluate "(let-cell [x y z]
           (define sum (+ (+ x y) z))
           (define s (extend (initial-situation (world:current)) (tell z 10)))
           (define l (extend s (tell x 1)))
           (define r (extend s (tell y 2)))
           (define checks (data:vector (observe l (cell:reference x))
                                       (observe r (cell:reference y))))
           (define j (situation:join s l r checks))
           (data:vector s l r j checks))")]
    (is (= 3 (count (sit/assignments joined))))
    (is (= [2 1 10] (mapv #(get-in % [:action :value]) (take 3 (sit/ancestry joined)))))
    (is (= 2 (count (sit/assignments (sit/join s left left [])))))
    (is (= :incompatible (sit/join left left right [])))
    (is (= :incompatible (sit/join s left right [(assoc (first observations) :versions #{})])))
    (is (every? #(sit/current? joined %) observations))
    (is (= [1 2 2] (mapv #(count (sit/assignments %)) [s left right]))))
  (doseq [wire ["" "(-> (+ x 0) z) (-> (+ y 0) z)"]]
    (let [m (evaluate
             (str "(let-cell [x y z] " wire "
               (define l (network [s] (flow:apply s (tell x 1))))
               (define r (network [s] (flow:apply s (tell " (if (empty? wire) "x" "y") " 2))))
               (flow:run (initial-situation (world:current)) (recover (both l r) flow:id)))"))]
      (is (= :failed (:status m)))
      (is (= [{:status :incompatible}] (:failures m)))
      (is (empty? (:answers m))))))

(deftest checked-recovery
  (let [[s o] (evaluate "(let-cell [x]
                      (define target (= x 1))
                      (define s (extend (initial-situation (world:current)) (tell x 2)))
                      (data:vector s (observe s (cell:reference target))))")]
    (is (= (:evidence o) (proof/checked-support s o)))
    (doseq [bad [(assoc o :evidence #{}) (assoc o :versions #{})
                 (assoc o :value true) (assoc o :status :pending)]]
      (is (thrown? Exception (proof/checked-support s bad))))
    (is (thrown? Exception (proof/checked-support (:parent s) o))))
  (let [m (evaluate "(let-cell [x]
       (define target (= x 1))
       (define bad (network [s] (flow:apply s (tell x 2))))
       (define fail (network [s] (flow:fail s (observe (data:get s :situation) (cell:reference target)))))
       (define inner (network [s] (flow:return s :inner)))
       (define outer (network [s] (flow:return s :outer)))
       (flow:run (initial-situation (world:current))
                 (recover (recover (then bad fail) inner) outer)))")]
    (is (= [:inner] (values m))))
  (is (thrown? Exception
               (evaluate "(let-cell [x]
                 (define fail (network [s] (flow:fail s (observe (data:get s :situation) (cell:reference x)))))
                 (flow:run (initial-situation (world:current)) (recover fail flow:id)))"))))

(deftest open-producers
  (let [[before partial done goal]
        (evaluate "(let-cell [a b unused]
          (define g (goal (cell:reference (= (+ a b) 3))
                     (data:vector (producer (cell:reference b) :B)
                                  (producer (cell:reference unused) :C)
                                  (producer (cell:reference a) :A))))
          (define s (initial-situation (world:current)))
          (define one (extend s (tell b 2)))
          (define two (extend one (tell a 1)))
          (data:vector (unresolved s g) (unresolved one g) (unresolved two g) (observe two g)))")]
    (is (= [:B :A] (mapv :agent before)))
    (is (= [:A] (mapv :agent partial)))
    (is (empty? done))
    (is (true? (:value goal)))
    (is (= 2 (count (:evidence goal))))))

(deftest scripted-tutorial
  (doseq [[name expected] [["world" [:initial :pending]]
                           ["join" [5 2 :incompatible]]
                           ["proofs" [true false 0 true]]
                           ["sequence" [1 :completed true]]
                           ["alternatives" [1 2]]
                           ["recovery" [2 true]]
                           ["develop" {:open 2 :before-receipt :suspended :integrated true
                                       :support 3 :remaining 0 :history 3}]
                           ["improve" [[:rejected 1 10] [true 3 13] [:rejected 2 11]]]]]
    (is (= expected (evaluate (slurp (io/resource (str "examples/" name ".lain"))))) name)))

(deftest receipt-order-does-not-choose-join-order
  (let [cursor (search/open-flow @library
                 "(let-cell [a b]
                    (define l (network [s] (flow:await s (cell:reference a) flow:id)))
                    (define r (network [s] (flow:await s (cell:reference b) flow:id)))
                    (flow:run (initial-situation (world:current)) (both l r)))")
        [a b] (search/requests cursor)
        deliver-one (fn [c receipt] (search/step (search/resume c receipt)))
        receipts [(assoc a :value 1) (assoc b :value 2)]
        lr (:machine (reduce deliver-one cursor receipts))
        rl (:machine (reduce deliver-one cursor (reverse receipts)))]
    (is (= 2 (count (search/requests cursor))))
    (is (= :completed (:status lr) (:status rl)))
    (is (= (values lr) (values rl)))
    (is (= [1 2] (mapv :value (first (values lr)))))
    (is (= [2 1] (mapv #(get-in % [:action :value])
                        (take 2 (sit/ancestry (get-in rl [:answers 0 :situation]))))))))

(deftest stale-postconditions-and-premature-termination
  (let [m (evaluate "(let-cell [a b ok]
           (-> (= a 1) ok) (-> (= b 1) ok)
           (define left (network [s] (flow:apply s (tell a 1))))
           (define check (network [s] (flow:check s (cell:reference ok))))
           (define right (network [s] (flow:apply s (tell b 2))))
           (flow:run (initial-situation (world:current)) (then (then left check) right)))")]
    (is (empty? (:answers m)))
    (is (= [{:status :stale}] (:failures m))))
  (is (thrown? Exception (evaluate
      "(let-cell [a]
         (define premature (network [s] (data:record :done :unsatisfiable)))
         (flow:run (initial-situation (world:current)) (either premature flow:id)))"))))

(deftest selective-repair-preserves-parser
  (let [trace (volatile! [])
        result (binding [search/*event* (fn [k x] (when (= k :schedule) (vswap! trace conj x)))]
                 (evaluate (slurp (io/resource "examples/develop.lain"))))
        tips (for [m @trace task (:ready m)] (get-in task [:state :situation]))
        paths (group-by #(mapv :value (reverse (keep :action (butlast (sit/ancestry %))))) tips)
        failed (first (get paths [1 1 0]))
        repaired (first (get paths [1 1 1]))]
    (is (true? (:integrated result)))
    (is (some? failed))
    (is (some? repaired))
    (when (and failed repaired)
      (is (= (sit/id (:parent failed)) (sit/id (:parent repaired))))
      (is (not= (sit/id failed) (sit/id repaired))))))
