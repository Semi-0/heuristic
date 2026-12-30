(ns tests.flow-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is testing]]
            [propagators.ids :as ids]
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

(defn- receiver [next-arms]
  (let [lib (world/library @library "search/receive.lain")]
    (search/open-flow lib
      (str "(let-cell [x y z gate]
              (define await-x (network [s] (flow:await s (cell:reference x) flow:id)))
              (define await-y (network [s] (flow:await s (cell:reference y) flow:id)))
              (define await-z (network [s] (flow:await s (cell:reference z) flow:id)))
              (define pair (flow:arm :pair (both await-x await-y)))
              (define received (network [s]
                (flow:return s (data:vector (data:get s :first)
                                (data:get (data:get s :arrival) :name)))))
              (define pause-for-check (network [s] (flow:await s (cell:reference gate) flow:id)))
              (define handle-one (network [s]
                (flow:next s :first (data:get (data:get s :arrival) :name)
                  :next (then pause-for-check (receive " next-arms " received)))))
              (flow:begin (initial-situation (world:current))
                (receive (data:vector pair (flow:arm :other await-z)) handle-one)))"))))

(defn- settle-receiver [cursor]
  (loop [c cursor]
    (if (= :running (get-in c [:machine :status])) (recur (search/step c)) c)))

(defn- submit-receipt [cursor req value]
  (settle-receiver (search/resume cursor (assoc req :value value))))

(deftest receive-preserves-nested-joins
  ;; The standalone arm reaches its suspension before both children.
  (let [start (settle-receiver (receiver "(data:vector pair)"))
        [z x y] (search/requests start)
        half (submit-receipt start x 7)
        gate (submit-receipt half z 9)
        [check] (search/requests gate)
        next (submit-receipt gate check true)
        final (submit-receipt next y 5)]
    (is (= 3 (count (search/requests start))))
    (is (= 1 (count (search/requests gate))))
    (is (= #{(:ticket check) (:ticket y)} (flow/outstanding (:machine gate))))
    (is (thrown? Exception (submit-receipt gate y 5)))
    (is (= [y] (search/requests next)))
    (is (thrown? Exception (submit-receipt next z 9)))
    (is (= [[:other :pair]] (values (:machine final))))
    (is (empty? (get-in final [:machine :joins])))
    (is (empty? (get-in final [:machine :inboxes])))))

(deftest receive-withdraws-replaced-arms
  (let [start (settle-receiver (receiver "(data:vector (flow:arm :pair await-y))"))
        [z x y] (search/requests start)
        gate (submit-receipt start z 9)
        next (submit-receipt gate (first (search/requests gate)) true)
        [fresh] (search/requests next)]
    (is (= (:cell y) (:cell fresh)))
    (is (not= (:ticket y) (:ticket fresh)))
    (is (= #{(:ticket fresh)} (flow/outstanding (:machine next))))
    (is (empty? (get-in next [:machine :joins])))
    (doseq [old [x y]] (is (thrown? Exception (submit-receipt next old 4))))
    (is (= [[:other :pair]] (values (:machine (submit-receipt next fresh 4)))))))

(deftest open-producer-plans
  (is (= {:before :suspended :open 1 :failed 1 :after :completed :answer true}
         (evaluate (slurp (io/resource "examples/compete.lain")))))
  ;; A new binary join can reverse execution without a host operation.
  (is (= [2] (values (run-plan "(flow:fold (network [f g] (then g f))
                                      (data:vector twice one))"))))
  (is (= [1] (values (run-plan "(all (data:vector one))"))))
  (is (= [1 2] (values (run-plan "(any (data:vector one two))"))))
  (is (thrown? Exception (run-plan "(all (data:vector))")))
  (doseq [[seed joins expected] [[false "(solve-unresolved :both)" 2]
                                 [false "(solve-unresolved both)" 2]
                                 [false "(solve-unresolved (network [a b] (then b a)))" 1]
                                 [true "(solve-with (goal:arrange both))" 1]]]
    (let [m (evaluate
             (str "(let-cell [x y]
                (define target (= (+ x y) 3))
                (define a (network [s] (flow:await s (cell:reference x) flow:id)))
                (define b (network [s] (flow:await s (cell:reference y) flow:id)))
                (define q (goal (cell:reference target)
                  (data:vector (producer (cell:reference x) a) (producer (cell:reference y) b))))
                (define give (network [s] (flow:return s q)))
                (define plan " joins ")
                (define seed (network [s] (flow:apply s (tell x 1))))
                (flow:run (initial-situation (world:current))
                  (then " (if seed "seed" "flow:id") " (then give plan))))"))]
      (is (= expected (count (flow/requests m))))
      (when (= expected 1)
        (let [s (-> m :waiting vals first :state :situation)]
          (is (= :pending (:status (world/observe (:world s) (:cell (first (flow/requests m)))))))
          (is (= (if seed 1 0) (count (sit/assignments s)))))))))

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

(deftest linked-recovery
  ;; Replacing the proposer leaves the verifier and recovery policy alone.
  (let [lib (search/prepare {'x (ids/new-node-id)})
        modules (fn [n]
                  [["check" "(define accepted (= (+ x 8) 50))
                             (define check (network [s] (flow:check s (cell:reference accepted))))"]
                   ["try" (str "(define attempt (network [s] (flow:apply s (tell x " n "))))")]
                   ["recover" "(define retry
                                 (network [s]
                                   (define failed (data:get s :situation))
                                   (define proof (ddb:explain failed (data:get s :failure)))
                                   (define prior (ddb:backjump failed proof))
                                   (flow:next s :signal :ok :situation (extend prior (tell x 42)))))"]
                   ["solve" "(flow:run (initial-situation (world:current))
                               (recover (then attempt check) (then retry check)))"]])
        run (fn [source] (:machine (search/open-flow lib source)))
        repaired (run (modules 41))
        direct (run (modules 42))]
    (is (> (:steps repaired) (:steps direct)))
    (doseq [m [repaired direct]]
      (is (= :completed (:status m)))
      (is (= [true] (values m)))
      (is (= 42 (get-in m [:answers 0 :situation :action :value]))))))

(deftest prepared-pure-continuations
  (let [cursor (search/open-flow @library
                 "(define test:finish (network [s] (data:record :done (+ 1 (data:get s :value)))))
                  (define test:choose (network [s]
                    (define x (data:get s :value))
                    (data:pick (< x 0) (data:record :done x)
                      (flow:next s :next test:finish :value (* 2 x)))))
                  (define test:repeat-step (network [s] (flow:next s :next test:repeat-step)))
                  (define test:unknown (network [s] (flow:next s :next flow:check)))
                  (define test:pause (network [s] (flow:next s :next test:finish :signal :wait)))
                  (flow:machine (data:record :next test:choose :final test:finish :repeat test:repeat-step
                    :other test:unknown :signal test:pause))")
        decide (search/prepare-query cursor :next)]
    (is (= [7 -1 9 7] (mapv #(decide {:value %}) [3 -1 4 3])))
    (is (= 0 (get-in cursor [:machine :steps])))
    (doseq [entry [:other :repeat :missing]]
      (is (thrown-with-msg? Exception #"Unknown or repeated"
                            ((search/prepare-query cursor entry) {:value 0}))))
    (is (thrown-with-msg? Exception #"cannot suspend"
                          ((search/prepare-query cursor :signal) {:value 0})))))

(deftest conditional-reducer
  (let [cursor (search/open-flow @library
          "(define test:add (network [s]
              (data:record :done (+ (data:get s :acc)
                (* (data:get s :context) (data:get s :item))))))
           (define test:maybe (network [s]
              (data:record :done (query:when (data:get s :ready)
                test:add 2 3 (data:get s :value)))))
           (flow:machine (data:record :next test:maybe :reducers (data:vector test:add)))")
        query (search/prepare-query cursor :next)
        run (fn [ready v]
              (let [calls (volatile! 0)]
                (binding [search/*event* (fn [op _] (when (= op :fold) (vswap! calls inc)))]
                  [(query {:ready ready :value v}) @calls])))]
    ;; An eager branch would attempt to multiply a keyword here.
    (is (= [3 0] (run false :absent)))
    (is (= [11 1] (run true 4)))
    (is (= [3 0] (run false 4)))
    (is (= [3 1] (run true 0)))))

(deftest ordered-membership-selection
  (let [cursor (search/open-flow @library
          "(define test:filter (network [s]
              (data:record :done (data:where-in (data:get s :rows)
                (data:get s :columns) (data:get s :values)))))
           (flow:machine (data:record :next test:filter))")
        query (search/prepare-query cursor :next)
        select (fn [xs cols vs] (query {:rows xs :columns cols :values vs}))
        a {:id 1 :region :north :via :north}
        b {:id 2 :via :south}
        c {:id 3 :via :north}
        rows [a b c a]
        columns [:region :via]
        keep-north #(select % columns [:north])]
    (is (= [a c a] (keep-north rows)))
    (is (= (keep-north rows) (select rows [:via :region :via] [:north :north])))
    (is (= (keep-north rows) (keep-north (keep-north rows))))
    (is (= (keep-north rows) (into (keep-north [a b]) (keep-north [c a]))))
    (is (= [] (select rows [] [:north])))
    (is (= [] (select rows columns [])))
    (is (= [{:live false}] (select [{} {:live true} {:live false}] [:live] [false])))
    (is (= [{:via nil}] (select [{} {:via nil}] [:via] [nil])))))

(deftest prepared-vector-fold
  (let [cursor (search/open-flow @library
          "(define test:add (network [s]
              (data:record :done (data:add (data:get s :acc)
                (+ (data:get s :item) (data:get s :context))))))
           (define test:sum (network [s]
              (data:record :done (+ (data:get s :item) (data:get s :acc)))))
           (define test:sum-row (network [s]
              (data:record :done (query:fold test:sum :none (data:get s :acc) (data:get s :item)))))
           (define test:cycle (network [s]
              (data:record :done (query:fold test:cycle :none 1 (data:vector (data:get s :item))))))
           (define test:effect (network [s]
              (data:record :done (data:get s :item) :signal :ok)))
           (define test:until (network [s]
              (define x (data:get s :item))
              (data:record :done (data:add (data:get s :acc) x) :stop (data:equal? x 0))))
           (define test:invalid-stop (network [s] (data:record :done (data:get s :item) :stop 1)))
           (define test:run (network [s]
              (data:record :done (query:fold (data:get s :rule) (data:get s :context)
                (data:get s :seed) (data:get s :items)))))
           (flow:machine (data:record :next test:run :unused flow:id
              :reducers (data:vector test:add test:sum test:sum-row test:cycle test:effect
                                     test:until test:invalid-stop)))")
        query (search/prepare-query cursor :next)
        {:keys [reducers unused]} (get-in cursor [:machine :ready 0 :state])
        [add sum-rule sum-row cycle-rule effect until invalid-stop] reducers
        events (volatile! [])
        run (fn [rule seed items context]
              (binding [search/*event* (fn [op id] (when (= op :fold) (vswap! events conj id)))]
                (query {:rule rule :seed seed :items items :context context})))
        shift #(run add %1 %2 %3)]
    (is (= [8] (shift [8] [] 1)))
    (is (empty? @events))
    (is (= [8 3 2 3] (shift [8] [2 1 2] 1)))
    (is (= (repeat 3 (:compiler-2/declaration-id add)) @events))
    (is (= [8 3 2 3] (shift (shift [8] [2] 1) [1 2] 1)))
    (is (= [2 1 2] (shift [] [2 1 2] 0)))
    (is (= [3 2 3] (shift [] [2 1 2] 1)))
    (is (= 12 (count @events)))
    (is (= 10 (run sum-row 0 [[1 2] [] [3 4]] 0)))
    (is (= 10 (run sum-rule 0 [1 2 3 4] 0)))
    (doseq [[rule items] [[cycle-rule [1]] [unused [1]] [unused []] [add {:not :a-vector}]]]
      (is (thrown-with-msg? Exception #"declared query reducer" (run rule [] items 0))))
    (doseq [bad [effect invalid-stop]]
      (is (thrown-with-msg? Exception #"optional Boolean" (run bad [] [0] 0))))
    (vreset! events [])
    (is (= [9 0] (run until [] [9 0 7 8] 0)))
    (is (= 2 (count @events)))
    (is (thrown-with-msg? Exception #"vector of Lain reducers"
                          (search/prepare-query
                           (search/open-flow @library
                             "(flow:machine (data:record :next flow:id :reducers (data:vector 3)))")
                           :next)))
    (is (= [9] (shift [] [8] 1)))
    (is (= 0 (get-in cursor [:machine :steps])))))

(deftest shared-inspector-reads-each-child-world
  (let [cursor (search/cursor @library
                 "(let-cell [x]
                    (define checking
                      (network [s]
                        (define w (world-of (data:get s :situation)))
                        (define ref (data:first (data:get s :outputs)))
                        (flow:next (ddb s) :observed (world:inspect w ref))))
                    (domain x (list 1 2 3))
                    (require (= x 3))
                    (solve checking x))")
        steps (take-while #(= :running (:status %)) (map :machine (iterate search/step cursor)))
        states (keep #(get-in % [:ready 0 :state]) steps)
        samples (map first (partition-by :observed (filter :observed states)))]
    (is (= [1 2] (mapv (comp :value :observed) samples)))
    (doseq [{:keys [situation observed]} samples]
      (let [id (:cell observed)]
        (is (= observed (world/inspect (:world situation) id)))
        (is (= :pending (:status (world/observe (get-in situation [:parent :world]) id))))
        (is (seq (:node/outputs observed)))
        (is (= #{{:source id :timestamp 1 :premises-status :active}}
               (:evidence observed) (:versions observed)))))))
