(ns tests.ddb-test
  (:require [clojure.test :refer [deftest is]]
            [propagators.cells.value :as value]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.network :as net]
            [search.adapter :as search]
            [world.primitives :as world]
            [search.proof :as proof]
            [tests.flow-test :refer [evaluate library]]
            [world.situations :as sit]))

(deftest incremental-enumeration
  (let [query "(let-cell [x] (domain x (list 1 2)) (require (= x 1)) (solve ddb x))"
        states (map :machine (take 32 (iterate search/step (search/cursor @library query))))
        first-answer (first (filter #(seq (:answers %)) states))
        terminal (last states)]
    (is (= :running (:status first-answer)))
    (is (= [[1]] (:answers first-answer)))
    (is (= :done (:status terminal)))
    (is (= (:answers first-answer) (get-in terminal [:done :answers])))
    (is (= 1 (get-in terminal [:done :recoveries])))
    (is (every? #(not-any? (fn [frame] (or (:parent frame) (:world frame)))
                            (get-in % [:ready 0 :state :stack])) states))))

(defn- cursor-observation [event payload]
  ;; Independently built Worlds have different host identities.
  (let [state (if (= event :schedule) (get-in payload [:ready 0 :state]) payload)
        w (get-in state [:situation :world])
        test (:current-test state)]
    [event
     (if (map? state) (select-keys state [:jumps :recoveries :nogoods :tells :answers]) state)
     (when w (mapv :action (take-while map? (iterate :parent (world/lineage w)))))
     (when (and w test) (mapv #(world/observe w %) (keep test [:goal :event])))]))

(defn- finish-cursor [cursor]
  (let [events (volatile! [])]
    (binding [search/*event* #(vswap! events conj (cursor-observation %1 %2))]
      (loop [c cursor]
        (if (= :running (get-in c [:machine :status]))
          (recur (search/step c))
          (do (is (not (contains? c ::search/plans)))
              [(:machine c) @events]))))))

(deftest cursor-reuses-only-input-free-applications
  (let [start (search/cursor @library
                "(let-cell [x] (domain x (list 1 2)) (require (= x 2)) (solve ddb x))")
        replay (fn [c] (contains? (second (::search/plans c))
                                  (get-in c [:machine :ready 0 :state :next])))
        seed (first (filter replay (take 32 (iterate search/step start))))
        [root plans] (::search/plans seed)
        f (get-in seed [:machine :ready 0 :state :next])
        {:keys [network in out] :as plan} (get plans f)
        topology (app/application-topology-for-result network out)
        retained #(get (second (::search/plans (search/step %))) f)
        [machine events :as trace] (finish-cursor seed)]
    (is (identical? root (:network seed)))
    (is (identical? plan (retained seed)))
    (is (not (identical? plan (retained (update seed :network vary-meta assoc :revision 1)))))
    (is (= [in] (:argument-ids topology)))
    (is (some? (:frame-id topology)))
    (is (= f (net/network-cell-strongest network (:operator-id topology))))
    (is (value/nothing? (net/network-cell-strongest network in)))
    (is (= [[2]] (get-in machine [:done :answers])))
    (is (some #(some (comp seq :versions) (last %)) events))
    (is (= trace (finish-cursor seed) (finish-cursor (dissoc seed ::search/plans))))
    (is (identical? plans (second (::search/plans seed))))
    (doseq [c [(assoc-in seed [:machine :status] :suspended)
               (assoc seed ::search/plans [root (zipmap (range 17) (repeat plan))])]]
      (is (not (contains? (search/step c) ::search/plans))))))

(deftest skip-unassigned-suffix
  (let [q "(let-cell [a b c]
             (domain a (list 1 2)) (domain b (range 1 5)) (domain c (range 1 5))
             (require (= a 0)) (solve ddb a b c))"
        r (search/run (search/question @library q))]
    (is (= :unsatisfiable (:status r)))
    (is (= 2 (:tells r) (:recoveries r)))
    (is (= 4 (:jumps r)))
    (is (= {{} #{}} (:knowledge r)))))

(deftest proof-library
  (let [[s child one two choice learned valid invalid jump resolved]
        (evaluate "(let-cell [a b]
           (define ok (> a 2))
           (define root (initial-situation (world:current)))
           (define x (extend root (tell a 1)))
           (define y (extend root (tell a 2)))
           (define z (extend x (tell b 4)))
           (define one (ddb:explain z (observe z (cell:reference ok))))
           (define two (ddb:explain y (observe y (cell:reference ok))))
           (define k (ddb:learn (data:record) one))
           (define choice (data:record :root-id (situation:root-id root) :source (cell:reference a)
                           :prefix (data:record) :values (data:vector 1 2) :remaining (data:vector)
                           :successful? false))
           (data:vector root z one two choice k (ddb:applicable? k x) (ddb:applicable? k y)
             (ddb:backjump z one) (ddb:resolve choice (data:vector one two))))")]
    (is (= (sit/id s) (sit/id jump)))
    (is (= 2 (count (sit/assignments child))))
    (is (= 1 (count (:literals one))))
    (is valid)
    (is (false? invalid))
    (is (empty? (:literals resolved)))
    (is (empty? (:context resolved)))
    (is (= {(:literals one) #{}} (:entries learned)))
    (is (= :none (proof/applicable (assoc learned :root-id (random-uuid))
                                   child (sit/assignments child))))
    (doseq [[frame failures]
            [[choice [one]] [choice [one one]] [choice [one two two]]
             [choice [one (assoc two :kind :success)]]
             [choice [one (assoc two :root-id (random-uuid))]]
             [choice [one (assoc-in two [:literals :other] 3)]]
             [(assoc choice :successful? true) [one two]]
             [(assoc choice :remaining [2]) [one two]]
             [(assoc choice :values [1 1]) [one one]]]]
      (is (thrown? Exception (proof/coverage frame failures))))
    (is (thrown? Exception (proof/backjump child two)))))

(deftest requirement-isolates-the-goal-from-its-conflict
  (let [[root prefix hit miss]
        (evaluate "(let-cell [x y]
          (define required (require (= (+ x y) 4)))
          (define root (initial-situation (world:current)))
          (define prefix (extend root (tell x 1)))
          (define hit (extend prefix (tell y 3)))
          (define miss (extend prefix (tell y 2)))
          (define sample
            (network [s]
              (data:vector (observe s (data:get required :goal))
                           (observe s (data:get required :event)))))
          (data:vector (sample root) (sample prefix) (sample hit) (sample miss)))")
        [goal event] miss]
    (is (= [:pending :pending :ready :ready] (mapv (comp :status first) [root prefix hit miss])))
    (is (= [:pending :pending :pending :ready] (mapv (comp :status second) [root prefix hit miss])))
    (is (true? (:value (first hit))))
    (is (false? (:value goal)))
    (is (= :conflict (:value event)))
    (is (= 2 (count (:evidence goal))))
    (is (= (:evidence goal) (:evidence event)))))
