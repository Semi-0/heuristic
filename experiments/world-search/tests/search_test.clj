(ns tests.search-test
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [clojure.java.io :as io]
            [clojure.test :refer [deftest is testing]]
            [propagators.cells.value :as value]
            [propagators.compiler-2.session :as session]
            [propagators.datastructures.support-collection :as collection]
            [propagators.experimental.visualization.data :as data]
            [propagators.ids :as ids]
            [propagators.network :as net]
            [search.adapter :as search]
            [search.model :as model]
            [search.stream :as stream]
            [search.tree :as tree]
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
  (let [source "(ddb:solve
                 '[(define a ((hypo-net 'one) [x] (+ x 1)))
                  (define a ((hypo-net 'two) [x] (+ x 2)))
                  (define unused ((hypo-net 'red) [x] x))
                  (define unused ((hypo-net 'blue) [x] x))
                  (require (= (a 0) 2))])"
        result (solve source)]
    (is (= '[[two red] [two blue]] (:answers result)))
    (is (= [{:requirement "(= (a 0) 2)" :result false :operands [1 2]
             :premises '{a one}}] (:conflicts result)))
    (is (pos? (:jumps result)))))

(deftest hypothetical-chain-follows-its-current-definition
  (let [cursor (search/cursor @library @chain)
        {:keys [outputs situation test]} (get-in cursor [:machine :ready 0 :state])
        [a b c] outputs
        result (get-in test [:checks 0 :operands 0])
        selected (reduce (fn [w [port label]] (world/extend w (world/tell port label)))
                         (:world situation) [[a 'plus-ten] [b 'triple] [c 'minus-four]])
        revise (fn [s [epoch status label]]
                 (let [evidence #{{:source b :timestamp epoch :premises-status status}}
                       update (collection/content {:base label :support evidence})]
                   (:session (session/advance s [(session/cell-input b update)]))))
        revisions [[2 :retracted 'triple] [3 :active 'triple]
                   [1 :active 'double] [4 :active 'double]]
        states (reductions revise (world/checkpoint selected) revisions)]
    (doseq [[s [status result-value epoch]] (map vector states
                                                 [[:ready 41 1] [:pending nil 2] [:ready 41 3]
                                                  [:ready 41 3] [:ready 26 4]])]
      (let [o (world/observe (world/current s) result)]
        (is (= status (:status o)))
        (is (= #{{:source a :timestamp 1 :premises-status :active}
                 {:source b :timestamp epoch :premises-status (if result-value :active :retracted)}
                 {:source c :timestamp 1 :premises-status :active}}
               (:versions o)))
        (when result-value (is (= result-value (:value o))))))))

(deftest direct-solve-output-order
  (let [clauses "'[(define a ((hypo-net 'first) [] 1))
                   (define b ((hypo-net 'second) [] 2))
                   (require (= (+ (a) (b)) 3))]"]
    (is (= '[[first second]] (:answers (solve (str "(ddb:solve " clauses ")")))))
    (is (= '[[second first]] (:answers (solve (str "(ddb:solve " clauses " '[b a])")))))
    (is (thrown? clojure.lang.ExceptionInfo
                 (search/expand (str "(ddb:solve " clauses " '[missing])"))))))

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
                 (search/expand (str "(ddb:solve '[(define n " ctor ") (require true)])")))))
  (doseq [candidate ["((hypo-net 'p) [x] x)" "((hypo-net 'q) [x y] x)"]]
    (is (thrown? clojure.lang.ExceptionInfo
                 (search/expand (str "(ddb:solve '[(define n ((hypo-net 'p) [x] x))"
                                     "(define n " candidate ") (require true)])"))))))

(deftest goal-cell-before-implementations
  (let [source "(define f ((hypo-net 'one) [x] (+ x 1)))
                (define f ((hypo-net 'ten) [x] (+ x 10)))
                (domain n (list 5 6))
                (define goal (= (f n) 15))"
        declared (model/declare-model @library source)
        id (get-in declared [:ports 'goal])
        attached (model/attach declared id)
        [first-body last-body] (model/implementations source)
        partial (model/supply attached first-body)
        ready (model/supply partial last-body)
        report (search/run (:session ready))]
    (doseq [m [attached partial ready]]
      (is (= id (session/scoped-binding-cell (:session m) (:frame m) 'goal))))
    (is (= [:pending :pending] (mapv #(-> % :session search/run :status) [attached partial])))
    (is (= :completed (:status report)))
    (is (= '[[ten 5]] (:answers report)))
    (is (= {:visited 2 :conflict 3 :answer 1} (frequencies (map :status (:tree report)))))
    (is (= 3 (count (:conflicts report))))
    (is (every? (comp seq :premises) (:conflicts report)))
    (is (thrown? Exception (model/supply ready last-body)))
    (is (thrown? Exception (model/attach declared (ids/new-node-id))))))

(deftest flat-questions-share-a-solver
  (doseq [[target status answers] [[4 :completed [[2]]] [5 :unsatisfiable []]]]
    (let [query (str "(domain x (list 1 2 3)) (define goal (= (* x x) " target ")) (ddb:solve goal)")
          result (solve query)]
      (is (= [status answers] [(:status result) (:answers result)])))))

(deftest model-file-selects-its-goal
  (let [source "(domain x (list 1 2)) (define goal (= x 1)) (define alternative (= x 2))"
        query (model/prepare-question @library (str source " (ddb:solve alternative)"))]
    (is (= 'alternative (:goal query)))
    (is (= [[2]] (:answers (search/run (:session query)))))
    (is (thrown-with-msg? Exception #"Expected one" (model/prepare-question @library source)))
    (is (thrown-with-msg? Exception #"Expected a Boolean definition cell"
                          (model/prepare-question @library (str source " (ddb:solve missing)"))))))

(deftest early-conflict-skips-hypothetical-subtree
  (let [source "(define a ((hypo-net 'one) [x] (+ x 1)))
                (define a ((hypo-net 'ten) [x] (+ x 10)))
                (define b ((hypo-net 'double) [x] (* x 2)))
                (define b ((hypo-net 'triple) [x] (* x 3)))
                (define c ((hypo-net 'minus-one) [x] (- x 1)))
                (define c ((hypo-net 'minus-four) [x] (- x 4)))"
        run (fn [check] (solve (str source " (define goal " check ") (ddb:solve goal)")))
        full (run "(= (c (b (a 5))) 41)")
        early (run "(= (a 5) 6)")
        losing (filter #(= '[a ten] (first (:path %))) (:tree early))]
    (is (= 8 (count (filter #(= 3 (count (:path %))) (:tree full)))))
    (is (= [14 8] (mapv :tells [full early])))
    (is (= '[[ten triple minus-four]] (:answers full)))
    (is (= (for [b '[double triple] c '[minus-one minus-four]] ['one b c]) (:answers early)))
    (is (= [[[['a 'ten]] :conflict {:literals [['a 'ten]] :context #{}}]]
           (mapv (juxt :path :status :nogood) losing)))
    (is (= [1 2 0] ((juxt :recoveries :jumps :pruned) early)))))

(deftest mixed-domain-reuses-a-premise-nogood
  (let [query "(domain batch (list 1 2))
               (define shift ((hypo-net 'one) [x] (+ x 1)))
               (define shift ((hypo-net 'ten) [x] (+ x 10)))
               (define goal (= (shift 5) 6))
               (define report (ddb:solve goal 5))
               (ddb:tree report)"
        s (:session (model/prepare-question @library query))
        settled (world/start s)
        report (world/base (world/result settled "question"))
        printed (world/base (world/result settled "projection"))
        rejected (filter #(#{:conflict :pruned} (:status %)) (:tree report))]
    (is (= '[[1 one] [2 one]] (:answers report)))
    (is (= [5 1 1] ((juxt :tells :recoveries :pruned) report)))
    (is (= [:conflict :pruned] (mapv :status rejected)))
    (is (= (:nogoods report) [(:nogood (first rejected))]))
    (is (= #{'{:literals [[shift ten]] :context #{}}} (set (map :nogood rejected))))
    (is (= (tree/drawing (:tree report)) printed))
    (is (re-find #"shift = ten · pruned · nogood \{shift = ten\}" printed))))

(deftest branch-limit-counts-child-situations
  (let [source "(domain x (list 1 2 3)) (define goal (< x 3)) "
        run (fn [n] (solve (str source "(ddb:solve goal " n ")")))]
    (doseq [[limit status answers tells] [[0 :branch-limit [] 0]
                                           [1 :branch-limit [[1]] 1]
                                           [2 :branch-limit [[1] [2]] 2]
                                           [3 :completed [[1] [2]] 3]
                                           [4 :completed [[1] [2]] 3]]]
      (is (= [status answers tells] ((juxt :status :answers :tells) (run limit)))))
    (let [impossible "(domain x (list 1 2)) (define goal (= x 3)) "]
      (is (= :branch-limit (:status (solve (str impossible "(ddb:solve goal 1)")))))
      (is (= :unsatisfiable (:status (solve (str impossible "(ddb:solve goal 2)"))))))
    (doseq [n [-1 1.5]]
      (is (thrown? Exception (run n))))))

(deftest compound-report-can-be-connected-before-its-answer
  (let [src "(define shift ((hypo-net 'one) [x] (+ x 1)))
             (define shift ((hypo-net 'ten) [x] (+ x 10)))
             (define goal (= (shift 5) 6))
             (define early (p:slot 'answer report))
             (define report (ddb:solve goal 1))
             early"
        {:keys [session output with-branch-limit]} (model/prepare-question @library src)
        done (world/start session)
        stopped (world/start (with-branch-limit 0))]
    (is (net/net? (world/result session "model-result")))
    (is (value/nothing? (world/result session output)))
    (is (= '[one] (world/base (world/result done output))))
    (is (= :branch-limit (:status (world/result done "question"))))
    (is (net/net? (world/result stopped "model-result")))
    (is (value/nothing? (world/result stopped output)))))

(deftest hypothetical-callable-through-a-partial-object
  (let [source "(define f ((hypo-net 'one) [x] (+ x 1)))
                (define f ((hypo-net 'ten) [x] (+ x 10)))
                (define options (let-cell [owner spare]
                                  (p:slot 'run f owner) (p:slot 'spare spare owner) owner))
                (define selected (p:slot 'run options))
                (define goal (= (selected 5) 15))"
        declared (model/declare-model @library source)
        wired (model/attach declared (get-in declared [:ports 'goal]))
        results (map (comp search/run :session) (reductions model/supply wired (model/implementations source)))]
    (is (= [:pending :pending :completed] (mapv :status results)))
    (is (= '[[ten]] (:answers (last results))))
    (is (= '[[f one]] (get-in (last results) [:nogoods 0 :literals])))))

(deftest proven-answer-before-all-hypotheses-are-supplied
  (let [source "(define f ((hypo-net 'one) [x] (+ x 1)))
                (define f ((hypo-net 'ten) [x] (+ x 10)))
                (define goal (= (f 5) 6))"
        declared (model/declare-model @library source)
        wired (model/attach declared (get-in declared [:ports 'goal]))
        snapshot (fn [m]
                   (let [s (world/start (:session m))
                         report (world/result s "model-result")]
                     (mapv #(world/base (data/slot-value (session/network s) report %))
                           '[status answer])))]
    (is (= [[:pending value/nothing] [:pending '[one]] [:completed '[one]]]
           (mapv snapshot (reductions model/supply wired (model/implementations source)))))))

(deftest shared-world-choice
  (let [source (slurp (io/resource "examples/shared.lain"))
        report (solve source)
        incompatible (solve (.replace source "(= a 10)" "(= a 6)"))]
    (is (= '[:completed [[double]] 2 1] ((juxt :status :answers :tells :recoveries) report)))
    (is (= '[[[transform increment]] [[transform double]]] (mapv :path (:tree report))))
    (is (= '[[transform increment]] (get-in report [:tree 0 :nogood :literals])))
    (is (= [:unsatisfiable [] 2 2] ((juxt :status :answers :tells :recoveries) incompatible)))
    (is (= #{["(= a 6)" [10 6]] ["(= b 16)" [9 16]]}
           (set (map (juxt :requirement :operands) (:conflicts incompatible)))))))

(deftest pending-requirement-does-not-hide-independent-conflict
  (let [report (solve "(domain x (list 1 2))
                       (domain y (list 3 4))
                       (require (= y 4))
                       (require (= x 2))")]
    (is (= '[[2 4]] (:answers report)))
    (is (= [4 1] ((juxt :tells :jumps) report)))
    (is (= '[[x 1]] (get-in report [:tree 0 :nogood :literals])))
    (is (= '[[y 3]] (get-in report [:tree 2 :nogood :literals])))))

(deftest each-situation-selects-its-own-failing-requirement
  (let [report (solve "(domain x (list 1 2))
                       (domain y (list 3 4))
                       (domain z (list 5 6))
                       (require (= z 6))
                       (require (= y 4))
                       (require (= x 2))")]
    (is (= [[2 4 6]] (:answers report)))
    (is (= [6 3 3] ((juxt :tells :recoveries :jumps) report)))
    (is (= '[[[x 1]] [[y 3]] [[z 5]]]
           (keep #(get-in % [:nogood :literals]) (:tree report))))))

(deftest local-choice-and-supported-wires
  (let [source (slurp (io/resource "examples/choose.lain"))
        seen (atom #{})
        report (binding [search/*event*
                         (fn [_ state]
                           (when-let [goal (get-in state [:test :goal])]
                             (when-let [w (get-in state [:situation :world])]
                               (let [{:keys [status evidence value]} (world/observe w goal)]
                                 (swap! seen conj [status (count evidence) value])))))]
                 (solve source))
        reversed (solve (.replace source "(choose transform)" "(choose transform data:reverse)"))
        incompatible (solve (.replace source "(<-> (transform 5) 10)" "(<-> 6 (transform 5))"))
        proof (get-in report [:tree 0 :nogood])]
    (is (= '[:satisfied [[double]] 2 1] ((juxt :status :answers :tells :recoveries) report)))
    (is (contains? @seen [:ready 1 10]))
    (is (contains? @seen [:ready 2 10]))
    (is (contains? @seen [:contradiction 2 value/contradiction]))
    (is (= '[[transform increment]] (:literals proof)))
    (is (= 1 (count (:context proof))))
    (is (= :active (:premises-status (first (:context proof)))))
    (is (= ['{transform increment} '{transform increment}] (mapv :premises (:conflicts report))))
    (is (every? #(value/contradiction? (:result %)) (:conflicts report)))
    (is (= [:answer] (mapv :status (:tree reversed))))
    (is (= (:answers report) (:answers reversed)))
    (is (= [:unsatisfiable []] ((juxt :status :answers) incompatible)))
    (is (thrown? Exception (solve (.replace source "(choose transform)" "(choose unknown)"))))))

(deftest wire-needs-a-choice-supported-answer
  (let [query "(domain n (list 1 2))
               (choose n)
               (define answer (= n 1))
               (<-> answer false)"
        report (solve query)]
    (is (= [[2]] (:answers report)))
    (is (= 1 (count (:conflicts report))))))

(deftest first-numeric-witness
  (let [direct (solve "(domain x (list 1 2 3)) (choose x) (<-> x 2)")
        numbers (solve (slurp (io/resource "examples/choose-numbers.lain")))
        expected (first (for [x [1 2 3] y [1 2 3] :when (= 4 (+ x y))] [x y]))]
    (is (= [:satisfied [[2]] 2] ((juxt :status :answers :tells) direct)))
    (is (= [:satisfied [expected] 4 0 0]
           ((juxt :status :answers :tells :jumps :pruned) numbers)))
    (is (= [[1] [1 1] [1 2] [1 3]] (mapv #(mapv second (:path %)) (:tree numbers))))))

(deftest early-chain-conflict-skips-a-subtree
  (let [source (slurp (io/resource "examples/choose-chain.lain"))
        full (solve (.replace source "(<-> stage 15)" ""))
        early (solve source)
        impossible (solve (.replace source "(<-> stage 15)" "(<-> stage 7)"))
        expected (first (for [[a offset] [['plus-one 1] ['plus-ten 10]]
                              [b scale] [['double 2] ['triple 3]]
                              [c amount] [['minus-one 1] ['minus-four 4]]
                              :when (= 41 (- (* (+ 5 offset) scale) amount))]
                          [a b c]))
        leaves #(count (filter (fn [node] (= 3 (count (:path node)))) (:tree %)))]
    (is (= [expected] (:answers full) (:answers early)))
    (is (= [14 8 2] (mapv :tells [full early impossible])))
    (is (= [8 4 0] (mapv leaves [full early impossible])))
    (is (= [0 2 4] (mapv :jumps [full early impossible])))
    (is (= '[[a plus-one]] (get-in early [:tree 0 :nogood :literals])))
    (is (= :unsatisfiable (:status impossible)))))

(deftest reused-choice-conflict-before-first-answer
  (let [r (solve (slurp (io/resource "examples/choose-reuse.lain")))
        [failure skipped] (filter #(= '[transform increment] (peek (:path %))) (:tree r))]
    (is (= '[:satisfied [[2 double]] 5 1] ((juxt :status :answers :tells :pruned) r)))
    (is (= [:conflict :pruned] (mapv :status [failure skipped])))
    (is (= (:nogood failure) (:nogood skipped)))
    (is (= '[[transform increment]] (get-in skipped [:nogood :literals])))))

(deftest numeric-resolution-backjumps-over-independent-input
  (let [report (solve (slurp (io/resource "examples/choose-backjump.lain")))
        full-paths (for [{:keys [path]} (:tree report) :when (= 3 (count path))]
                     (mapv second path))]
    (is (= [:satisfied [[3 7 2]] 12 2 2]
           ((juxt :status :answers :tells :resolutions :jumps) report)))
    (is (= [[1 7 1] [1 7 2] [2 7 1] [2 7 2] [3 7 1] [3 7 2]] full-paths))
    (is (= '#{[[x 1]] [[x 2]] [[x 3] [z 1]]} (set (map :literals (:nogoods report)))))))

(deftest solve-at-a-wired-cell
  (let [source (slurp (io/resource "examples/solve-cell.lain"))
        cur (search/cursor @library source)
        s (get-in cur [:machine :ready 0 :state])
        root (get-in s [:situation :world])
        target (world/observe root (get-in s [:test :goal]))
        out (solve source)
        reversed (solve (.replace source "(<-> result 41)" "(<-> 44 result)"))]
    (is (true? (get-in s [:test :wire])))
    (is (= (get-in cur [:model :goal-id]) (:cell target)))
    (is (= [41 [(get-in cur [:model :fact-id])]]
           [(:value target) (mapv :source (:evidence target))]))
    (is (empty? (:answers s)))
    (is (= '[[plus-ten triple minus-four]] (:answers out)))
    (is (= '[[plus-ten triple minus-one]] (:answers reversed)))
    (is (= [14 7] ((juxt :tells :recoveries) out)))
    (is (= :branch-limit (:status (solve (.replace source "(ddb:solve-all result)" "(ddb:solve result 1)")))))
    (is (thrown-with-msg? Exception #"named endpoint"
                          (solve (.replace source "(ddb:solve-all result)" "(ddb:solve a)"))))))

(deftest selecting-a-wire-preserves-other-constraints
  (let [src "(domain x (list 1 2 3))
             (define doubled (* x 2))
             (define incremented (+ x 1))
             (<-> doubled 4)
             (<-> incremented 3)
             (define report (ddb:solve incremented))
             (p:slot 'answers report)"
        query (model/prepare-question @library src)
        started (world/start (:session query))]
    (is (= [[2]] (world/base (world/result started (:output query)))))
    (is (= :unsatisfiable (:status (solve (.replace src "doubled 4" "doubled 6")))))
    (is (= [[2]] (:answers (solve "(domain x (list 1 2 3)) (<-> x 2) (ddb:solve x)"))))
    (is (thrown? Exception (solve "(domain x (list 1 2)) (ddb:solve x) (<-> x 2)")))))

(deftest constraint-before-hypotheses
  (let [goal "(define result (f 5)) (<-> result 15) (ddb:solve result)"
        one "(define f ((hypo-net 'one) [x] (+ x 1)))"
        ten "(define f ((hypo-net 'ten) [x] (+ x 10)))"
        triple "(define f ((hypo-net 'triple) [x] (* x 3)))"
        failed (str goal one)
        revised (str failed ten)
        known (solve revised)]
    (is (= :unsatisfiable (:status (solve failed))))
    (is (= '[[ten]] (:answers known)))
    (is (= :satisfied (:status known)))
    (is (= '[[ten]] (:answers (solve (str revised triple)))))
    (is (= '[[ten] [triple]] (:answers (solve (.replace (str revised triple) "ddb:solve" "ddb:solve-all")))))
    (is (= (:answers known) (:answers (solve (str one ten goal)))))
    (is (thrown? Exception (solve (str revised ten))))
    (is (thrown? Exception (solve (str revised "(define other 5)"))))))

(defn- settle [cursor]
  (loop [c cursor]
    (if (= :running (get-in c [:machine :status]))
      (recur (search/step c))
      (get-in c [:machine :done]))))

(deftest open-choices-feed-back-the-winning-world
  (let [m (model/watch (stream/console @library)
                       "(ddb:open f) (define result (f 5)) (<-> result 15) (ddb:solve result)")
        wired (model/listen m '(console:out result))
        fail (model/offer wired '(define f ((hypo-net 'one) [x] (+ x 1))))
        success (model/offer fail '(define f ((hypo-net 'ten) [x] (+ x 10))))
        more (model/offer success '(define f ((hypo-net 'triple) [x] (* x 3))))
        cur (model/snapshot more)
        found (settle cur)
        turn (model/publish more cur found)
        port (get-in m [:ports 'result])
        chosen (get-in m [:ports (get-in m [:selectors 'f])])
        fact (get-in m [:ports (get-in m [:links 'result :fact])])
        before (world/observe (get-in cur [:machine :ready 0 :state :situation :world]) port)
        w (world/current (:session turn))
        after (world/observe w port)]
    (is (= :open (:status (settle (model/snapshot m)))))
    (is (= :open (:status (settle (model/snapshot fail)))))
    (is (= :unsatisfiable (:status (settle (model/snapshot (model/close fail 'result))))))
    (is (= '[:satisfied [[ten]] 2] ((juxt :status :answers :tells) found)))
    (is (= #{fact} (set (map :source (:evidence before)))))
    (is (= [15 :ready #{chosen fact}] [(:value after) (:status after) (set (map :source (:evidence after)))]))
    (is (= 'ten (:value (world/observe w chosen))))
    (is (= [chosen] (mapv :source (:evidence (world/observe w (get-in m [:ports 'f]))))))
    (is (= [15] (mapv #(get-in % [:boundary/payload :value]) (:requests turn))))
    (is (= port (session/scoped-binding-cell (:session turn) (:frame m) 'result)))
    (is (thrown? Exception (model/offer fail '(define f ((hypo-net 'one) [x] x)))))
    (is (thrown? Exception (model/offer fail '(define f ((hypo-net 'two) [x y] x)))))
    (is (thrown? Exception (model/offer fail '(define g ((hypo-net 'other) [x] x)))))
    (is (thrown? Exception (model/offer (model/close fail 'result) '(define f ((hypo-net 'late) [x] x)))))))

(defn- transcript [source]
  (with-out-str (stream/run @library (io/reader (java.io.StringReader. source)) settle)))

(deftest open-transcripts
  (let [goal "(ddb:open f) (define result (f 5)) (<-> result 15) "
        first-only (str goal "(ddb:solve result) (console:out f) ")
        all (str goal "(define report (ddb:solve-all result)) (console:out (p:slot 'answers report)) ")
        one "(define f ((hypo-net 'one) [x] (+ x 1)))\n"
        ten "(define f\n ((hypo-net 'ten) [x] (+ x 10)))\n"
        triple "(define f ((hypo-net 'triple) [x] (* x 3)))\n"
        close "(ddb:close result)"]
    (is (= "{:status :unsatisfiable}\n" (transcript (str first-only one close))))
    (is (= "network\n[[f ten 1]]\n{:status :satisfied}\n" (transcript (str first-only one ten triple))))
    (is (= "[]\n[[ten]]\n[[ten] [triple]]\n{:status :completed}\n" (transcript (str all one ten triple close))))
    (is (thrown? Exception (transcript (str all one "(ddb:close other)"))))
    (is (thrown? Exception (transcript (str first-only "(define f"))))))

(deftest infer-open-choices-in-dataflow-order
  (let [solution "(<-> result 15) (ddb:solve result)"
        families #(get (model/watch @library (str % " " solution)) :choices)]
    (is (= '[a b c] (families "(define result (c (b (a 5))))")))
    (is (= '[a b] (families "(define helper (network [f] (f 5)))
                              (define x (a 5)) (define result (+ (b x) (a 2)))")))
    (is (= '[a] (families "(define result (helper (a 5))) (define helper (network [n] n))")))
    (is (= '[f] (families "(define note '(ignore x)) (define result (f 5))")))
    (is (= '[b a unused] (families "(ddb:open b a unused) (define result (b (a 5)))")))
    (is (= (transcript "(ddb:open f) (define result (f 5)) (<-> result 15) (ddb:solve result)
                        (console:out result) (define f ((hypo-net 'ten) [x] (+ x 10)))")
           (transcript "(define result (f 5)) (<-> result 15) (ddb:solve result)
                        (console:out result) (define f ((hypo-net 'ten) [x] (+ x 10)))")))))

(deftest explicit-choice-argument
  (let [helper "(define apply-to (network [transform x] (transform x))) "
        wire " (<-> result 15) (ddb:solve result)"
        end (str wire " (console:out result) (define f ((hypo-net 'ten) [x] (+ x 10)))")
        program #(str helper "(define result (apply-to " % " 5))")
        marked (program "(ddb:choice f)")]
    (is (= (transcript (str "(ddb:open f) " (program "f") end))
           (transcript (str marked end))
           (transcript (str "(ddb:open f) " marked end))
           "15\n[[f ten 1] [observation 15 1]]\n{:status :satisfied}\n"))
    (is (stream/live-source? (str marked end)))
    (is (stream/live-source? (str "(ddb:open f) " marked wire)))
    (is (not (stream/live-source? (str "(define result (f 5))" wire
                                      " (define f ((hypo-net 'ten) [x] (+ x 10)))"))))
    (doseq [arg ["f" "(ddb:choice)" "(ddb:choice f g)" "(ddb:choice 5)" "(ddb:choice apply-to)"]]
      (is (thrown? Exception (model/watch @library (str (program arg) wire)))))
    (is (thrown? Exception (model/watch @library (str "(ddb:open g) " marked wire))))))
