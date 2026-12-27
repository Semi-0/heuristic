(ns tests.live-test
  (:require [clojure.test :refer [deftest is]]
            [observatory.controller :as controller]
            [observatory.swe.programs :as programs]
            [propagators.cell-evaluator :as evaluator]
            [propagators.cells.value :as value]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]
            [propagators.network :as net]
            [search.adapter :as search]
            [search.flow :as flow]
            [search.live :as live]
            [world.program :as program]
            [world.primitives :as world]))

(def library (delay (live/install (controller/compiler))))
(def program (delay (programs/composed "seek")))

(defn start []
  (live/open! (world/source @library "seek.lain" @program)))

(defn requests [owner run]
  (flow/requests (:machine (live/state owner run))))

(defn values [owner]
  (update-vals (host/interface-values owner) :value))

(deftest linked-modules-preserve-live-slots
  ;; The consumer closes over a later definition. Its input shadows
  ;; a module name. The unused slot stays open throughout both forks.
  (let [modules [["consumer" "(define add (network [offset] (+ offset ((slot :part) packet))))"]
                 ["provider" "(define offset 100)
                              (define packet (struct :part receipt0 :future receipt1))"]
                 ["result" "(add 3)"]]
        next-run (random-uuid)]
    (doseq [base [@library (session/rerun @library next-run)]]
      (let [[compiled file] (program/link base "live" modules)
            root (world/current (world/start compiled))
            target (session/source-result-cell compiled file)
            branch #(world/extend root (world/tell "receipt0" %))
            left (branch 4)
            right (branch 12)]
        (is (= (session/session-identity base) (session/session-identity compiled)))
        (is (= "(add 3)" (get (session/source-files compiled) file)))
        (is (thrown? Exception (session/binding-cell compiled 'packet)))
        (is (= :pending (:status (world/observe root target))))
        (is (= [7 15] (mapv #(:value (world/observe % target)) [left right])))
        (is (seq (:evidence (world/observe left target))))
        (is (= (:evidence (world/observe left "receipt0"))
               (:evidence (world/observe left target))))
        (is (= :pending (:status (world/observe left "receipt1"))))
        (is (= :pending (:status (world/observe root target))))))))

(deftest linked-modules-have-unambiguous-declarations
  (doseq [modules [[["a" "(define f 1)"] ["b" "(define f 2)"]]
                   [["a" "(+ 1 1)"] ["b" "(define g 2)"]]
                   [["a" "(load-lain \"outside.lain\")"]]
                   []]]
    (is (thrown? clojure.lang.ExceptionInfo (program/link @library "invalid" modules)))))

(deftest prepared-steps-read-current-arguments
  (let [source "(load-lain \"search/session.lain\")
                (define sample-inputs
                  (network [s]
                    (define ports (data:get s :ports))
                    (define facts (situation:facts (data:get s :situation)))
                    (define pending (data:exclude ports (data:keys facts)))
                    (if (data:empty? pending)
                      (flow:return s (data:values facts ports))
                      (flow:await s (data:first pending) sample-inputs))))
                (define stream
                  (search:connect (flow:machine (data:record
                    :ports (data:vector (cell:reference receipt0) (cell:reference receipt1))
                    :templates (flow:templates (world:current) (data:vector sample-inputs))
                    :situation (initial-situation (world:current)) :next sample-inputs))))"
        installs (atom 0)
        install @#'search/application]
    (with-redefs-fn {#'search/application (fn [n f] (swap! installs inc) (install n f))}
      (fn []
        (doseq [[n a b] [[1 11 19] [2 23 37]]]
          (let [owner (live/open! (world/source @library "prepared.lain" source))]
            (try
              (doseq [x [a b]]
                (live/submit! owner 'stream (assoc (first (requests owner 'stream)) :value x)))
              (is (= [a b] (get-in (live/state owner 'stream) [:machine :answers 0 :value])))
              (is (= n @installs))
              (finally (host/close! owner)))))))))

(deftest independent-worlds-from-unstarted-declarations
  ;; A private interpreter can sample its untouched program repeatedly.
  ;; Reopen only after closing the previous owner. This is a new World
  ;; inside one compiler run. session/rerun supplies a new run identity.
  (let [source (world/source @library "seek.lain" @program)
        run 'swe:active
        root (session/binding-cell source 'world:root)
        pending? #(value/nothing? (net/network-cell-strongest (session/network source) root))
        prior (atom [])
        seen (atom #{})]
    (dotimes [turn 4]
      (is (pending?))
      (let [owner (live/open! source)]
        (try
          (let [[first-job other :as jobs] (requests owner run)
                initial (live/state owner run)
                branch (get-in initial [:machine :waiting (:ticket first-job) :state])
                w (get-in branch [:situation :world])]
            (is (= 2 (count jobs)))
            (is (zero? (:version initial)))
            (is (empty? (get-in branch [:knowledge :entries])))
            (is (= (:checkpoint first-job) (:id (world/lineage w))))
            (is (not (@seen (:checkpoint first-job))))
            (swap! seen conj (:checkpoint first-job))
            (is (every? #(= :pending (:status (world/observe w %))) ["receipt0" "receipt1" "integrated"]))
            (doseq [old @prior]
              (is (thrown? Exception (live/submit! owner run (assoc old :value true)))))
            (is (= initial (live/state owner run)))
            (swap! prior into jobs)
            (if (even? turn)
              (let [changed (live/submit! owner run (assoc first-job :value (str "rejected-" turn)))
                    [sibling repair] (requests owner run)]
                (is (= other sibling))
                (is (seq (get-in changed [:machine :waiting (:ticket repair) :state :knowledge :entries])))
                (swap! prior conj repair))
              (do
                (live/submit! owner run (assoc other :value true))
                (let [result (live/submit! owner run (assoc first-job :value true))]
                  (is (= :completed (get-in result [:machine :status])))
                  (is (= 2 (count (:evidence (last (get-in result [:machine :answers 0 :observations])))))))))
            (is (= :pending (:status (world/observe w "integrated"))))
            (is (empty? (host/failures owner))))
          (finally (host/close! owner))))
      (is (pending?)))))

(deftest fresh-run-of-the-same-program
  (let [original (start)
        snapshot (host/current-session original)
        [old] (requests original 'swe:active)
        id (session/session-identity snapshot)
        next-run (random-uuid)]
    (host/close! original)
    (let [owner (live/open! (session/rerun snapshot next-run))]
      (try
        (is (= (assoc id :run-id next-run) (session/session-identity (host/current-session owner))))
        (is (= (session/source-files snapshot) (session/source-files (host/current-session owner))))
        (is (= 2 (get (values owner) [:waiting "proof"])))
        (is (thrown? Exception (live/submit! owner 'swe:active (assoc old :value true))))
        (let [[fresh] (requests owner 'swe:active)]
          (is (not= (:ticket old) (:ticket fresh)))
          (is (= 1 (:version (live/submit! owner 'swe:active (assoc fresh :value "trial-2")))))
          (is (= 2 (count (requests owner 'swe:active)))))
        (finally (host/close! owner))))))

(deftest rerun-during-public-check
  (let [run 'team:search
        code (controller/contract-source [[{:id "a" :needs []} {:id "b" :needs []}]]
                                         [{:id "check-a" :needs ["a"]}])
        original (live/open! (world/source @library "graph.lain" code))
        [a b] (requests original run)
        [snapshot check]
        (try
          (let [{:keys [machine]} (live/submit! original run (assoc a :value 1))
                [pending :as deliverable] (requests original run)]
            (is (= 1 (count deliverable)))
            (is (= #{(:ticket b) (:ticket pending)} (flow/outstanding machine)))
            [(host/current-session original) pending])
          (finally (host/close! original)))
        id (random-uuid)
        fresh (live/open! (session/rerun snapshot id))]
    (try
      (let [s (host/current-session fresh)
            [first-job other :as jobs] (requests fresh run)]
        (is (= (assoc (session/session-identity snapshot) :run-id id) (session/session-identity s)))
        (is (= code (get (session/source-files s) "graph.lain")))
        (is (= 2 (count jobs)))
        (doseq [[old value] [[a 1] [b 2] [check true]]]
          (is (thrown? Exception (live/submit! fresh run (assoc old :value value)))))
        (is (zero? (:version (live/state fresh run))))
        (live/submit! fresh run (assoc first-job :value 3))
        (live/submit! fresh run (assoc (first (requests fresh run)) :value true))
        (is (= [other] (requests fresh run)))
        (is (= :completed (get-in (live/submit! fresh run (assoc other :value 4))
                                  [:machine :status]))))
      (finally (host/close! fresh)))))

(deftest open-session-recovery
  (let [owner (start)
        before (host/current-session owner)
        initial (session/session-identity before)
        run 'swe:active
        [r1 r2] (requests owner run)
        failed (assoc r1 :value "trial-1")]
    (try
      (is (satisfies? session/OpenSession before))
      (is (= @program (get (session/source-files before) "seek.lain")))
      (is (= {[:status "proof"] :suspended [:waiting "proof"] 2 [:steps "proof"] 8}
             (values owner)))
      (is (= 1 (:version (live/submit! owner run failed))))
      (let [[sibling retry] (requests owner run)
            state (live/state owner run)
            task (get-in state [:machine :waiting (:ticket retry) :state])]
        (is (= r2 sibling))
        (is (= :repair (get-in task [:request :kind])))
        (is (seq (get-in task [:knowledge :entries])))
        (is (= (:checkpoint r1) (:checkpoint retry)))
        (is (not= (:ticket r1) (:ticket retry)))
        (doseq [bad [failed (assoc retry :value true :checkpoint (random-uuid))
                     (assoc retry :value true :cell (:cell sibling)) (assoc retry :value {})]]
          (is (thrown? Exception (live/submit! owner run bad)))
          (is (= state (live/state owner run))))
        ;; Both receipts were issued before either publication was made.
        (let [workers (mapv #(future (live/submit! owner run (assoc % :value true))) [retry sibling])]
          (is (= #{2 3} (set (map (comp :version deref) workers))))))
      (is (= initial (session/session-identity (host/current-session owner))))
      (is (= {[:status "proof"] :completed [:waiting "proof"] 0 [:steps "proof"] 15}
             (values owner)))
      (is (= 2 (count (:evidence (last (get-in (live/state owner run) [:machine :answers 0 :observations]))))))
      (is (empty? (host/failures owner)))
      (is (zero? (host/pending-count owner)))
      (finally (host/close! owner)))
    (is (= :closed (host/lifecycle owner)))
    (is (thrown? Exception (live/submit! owner run failed)))))

(deftest nested-teams-and-fresh-ports
  (let [run 'team:search
        code (controller/open-source [[{:id "a"} {:id "b"} {:id "c"}]])
        open #(live/open! (world/source @library "graph.lain" %))
        groups (str "(define team:root (team:combine (team:job \"a\" receipt0) "
                    "(team:group (team:job \"b\" receipt1) (team:job \"c\" receipt2))))\n")
        nested (str (subs code 0 (.indexOf code "(define team:root")) groups
                    (subs code (.indexOf code "(define accepted")))
        original (open code)
        snapshot (host/current-session original)
        old (requests original run)]
    (host/close! original)
    (is (= 3 (count old)))
    (doseq [start [#(open nested) #(live/open! (session/rerun snapshot (random-uuid)))]]
      (let [owner (start)]
        (try
          (let [tickets (requests owner run)
                root (get-in (live/state owner run) [:machine :waiting (:ticket (first tickets))
                                                     :state :situation :world])]
            (is (= 3 (count tickets)))
            (is (= :pending (:status (world/observe root "accepted"))))
            (is (thrown? Exception (live/submit! owner run (assoc (first old) :value true))))
            (doseq [r (reverse tickets)] (live/submit! owner run (assoc r :value true)))
            (let [machine (:machine (live/state owner run))
                  tip (get-in machine [:answers 0 :situation :world])
                  verdict (world/observe tip "accepted")]
              (is (= :completed (:status machine)))
              (is (true? (:value verdict)))
              (is (= 3 (count (:evidence verdict))))
              (is (= :pending (:status (world/observe root "accepted"))))))
          (finally (host/close! owner)))))))

(deftest judge-only-needs-open-ports
  (let [owner (start) run 'swe:active]
    (try
      (let [frontier (programs/prepare-frontier (controller/compiler) (programs/frontier-modules programs/current-edition))
            evaluate evaluator/*evaluate-cell*
            conflicts (atom [])
            check (fn [id message network]
                    (let [[_ n :as result] (evaluate id message network)]
                      (when (value/contradiction? (net/network-cell-strongest n id))
                        (swap! conflicts conj id))
                      result))
            judge (fn [kind observed]
                    (binding [evaluator/*evaluate-cell* check]
                      (:tell (programs/policy frontier (live/state owner run) :judge
                               {:event {:kind kind :observed observed :background false :preview false}}))))
            coverage {:candidate "c" :test "probe" :requirements ["probe" "guard"] :pending []
                      :checks [{:candidate "c" :test "guard" :experiment "t" :kind "passed"}
                               {:candidate "c" :test "probe" :experiment "s" :kind "pending"}]}
            verdict (fn [facts value]
                      (binding [evaluator/*evaluate-cell* check]
                        (programs/policy frontier (live/state owner run) :judge
                          {:event {:kind "verify" :observed value :experiment "s" :coverage facts
                                   :background false :preview false}})))
            waiting (get-in (live/state owner run) [:machine :waiting])
            probe (first (filter #(= "reproduce" (get-in waiting [(:ticket %) :state :request :target :id]))
                                 (requests owner run)))]
        (is (true? (judge "probe" false)))
        (is (false? (judge "guard" true)))
        (is (nil? (:winner (verdict coverage true))))
        (live/submit! owner run (assoc probe :value true))
        (is (false? (judge "probe" false)))
        (is (true? (judge "verify" false)))
        (is (false? (judge "verify" true)))
        (is (= "c" (:winner (verdict coverage true))))
        (doseq [incomplete [(assoc coverage :pending ["next"])
                            (assoc coverage :requirements ["probe" "probe"])
                            (update coverage :checks subvec 1)
                            (assoc-in coverage [:checks 0 :candidate] "other")
                            (assoc-in coverage [:checks 0 :kind] "failed")
                            (assoc-in coverage [:checks 1 :experiment] "stale")]]
          (is (nil? (:winner (verdict incomplete true)))))
        (doseq [observed [false "unknown"]]
          (is (nil? (:winner (verdict coverage observed)))))
        ;; Ordinary rulings must not create even transient contradictions.
        (is (empty? @conflicts)))
      (finally (host/close! owner)))))

(deftest composable-ports-and-late-binding
  (let [src "(define example:task
               (network [port]
                 (define wait (network [s] (flow:await s port flow:id)))
                 (search:connect (flow:begin (initial-situation (world:current)) wait))))
             (define example:a (example:task (cell:reference receipt0)))
             (define example:b (example:task (cell:reference receipt1)))
             (search:observe \"a\" example:a)
             (search:observe \"b\" example:b)"
        owner (live/open! (world/source @library "pair.lain" src))
        a 'example:a b 'example:b
        r (assoc (first (requests owner a)) :value 9)
        other (requests owner b)
        before (session/session-identity (host/current-session owner))]
    (try
      (is (= 1 (count other)))
      (is (thrown? Exception (live/submit! owner b r)))
      (host/extend-source! owner "(define example:watch ((slot :waiting) example:a))")
      (let [remaining #(world/base (session/binding-value (host/current-session owner) 'example:watch))]
        (is (= 1 (remaining)))
        (is (= :completed (get-in (live/submit! owner a r) [:machine :status])))
        (is (= 0 (remaining))))
      (is (= other (requests owner b)))
      (is (= :suspended (get (values owner) [:status "b"])))
      (is (= :completed (get-in (live/submit! owner b (assoc (first other) :value false))
                                 [:machine :status])))
      (is (= before (session/session-identity (host/current-session owner))))
      (finally (host/close! owner)))))

(def runner-library
  (delay (-> @library
             (world/library "search/receive.lain")
             (world/library "search/runner.lain"))))

(defn- run-counter [limit plan]
  (let [source (str "(let-cell []
                    (define zero (network [s] (flow:return s 0)))
                    (define inc1 (network [s] (flow:return s (data:inc (data:get s :value)))))
                    (define more (network [s] (< (data:get s :value) " limit ")))
                    (define body " plan ")
                    (flow:run (initial-situation (world:current)) (then zero body)))")
        depths (atom [])
        machine (binding [search/*event* (fn [event m]
                                           (when (= :schedule event)
                                             (swap! depths conj (count (get-in m [:ready 0 :frames])))))]
                  (world/base (world/result (world/start (world/source @runner-library "loop" source)) "loop")))]
    {:answers (mapv :value (:answers machine)) :steps (:steps machine)
     :depth (apply max @depths) :status (:status machine) :failures (:failures machine)}))

(deftest runner-is-a-continuation
  (let [plain "(runner:while more inc1)"
        explicit "(runner:make (network [s again] (if (more s) (then inc1 again) flow:id)))"
        short (run-counter 2 plain)
        long-run (run-counter 40 plain)]
    (is (= [0] (:answers (run-counter 0 plain))))
    (is (= short (run-counter 2 explicit)))
    (is (= [40] (:answers long-run)))
    (is (= (:depth short) (:depth long-run)))
    (is (= [3] (:answers (run-counter 2 "(then (runner:while more inc1) inc1)"))))
    (is (= [[2 2]] (:answers (run-counter 2 "(both (runner:while more inc1) (runner:while more inc1))"))))
    (let [expired (run-counter 40 "(with-budget (data:record :steps 6) (runner:while more inc1))")]
      (is (= :failed (:status expired)))
      (is (= [{:status :budget}] (:failures expired))))))

(defn- prove-witnesses [owner failed-index]
  (let [run 'stream
        initial (requests owner run)
        submit #(-> (live/submit! owner run (assoc %1 :value %2)) :machine)
        wrong (initial failed-index)
        other (initial (- 1 failed-index))
        repaired (submit wrong 0)
        [sibling retry] (flow/requests repaired)]
    (is (= 2 (count initial)))
    (is (= other sibling))
    (is (= (select-keys wrong [:cell :checkpoint]) (select-keys retry [:cell :checkpoint])))
    (is (not= (:ticket wrong) (:ticket retry)))
    (is (= :repair (get-in repaired [:waiting (:ticket retry) :state :request :kind])))
    (is (thrown? Exception (submit wrong 5)))
    (is (= [other retry] (requests owner run)))
    (let [half (submit other ([7 5] failed-index))]
      (is (= :suspended (:status half)))
      (is (= [retry] (flow/requests half)))
      (is (= 1 (get (values owner) [:waiting "witnesses"]))))
    (let [done (submit retry ([5 7] failed-index))
          answer (first (:answers done))]
      (is (= :completed (:status done)))
      (is (= 3 (:calls done)))
      (is (= [true] (mapv :value (:answers done))))
      (is (= [1 1 2] (mapv (comp count :evidence) (:observations answer))))
      (is (empty? (flow/outstanding done)))
      (is (empty? (:inboxes done)))
      (is (empty? (host/failures owner)))
      (is (thrown? Exception (submit retry 7)))
      (is (= :completed (get (values owner) [:status "witnesses"]))))
    initial))

(deftest runner-repairs-one-arm-across-arrival-orders
  (let [owner (live/open! (world/library @runner-library "examples/session-runner.lain"))
        [prior snapshot] (try [(prove-witnesses owner 0) (host/current-session owner)]
                              (finally (host/close! owner)))
        fresh (live/open! (session/rerun snapshot (random-uuid)))]
    (try
      (is (thrown? Exception (live/submit! fresh 'stream (assoc (first prior) :value 5))))
      (prove-witnesses fresh 1)
      (finally (host/close! fresh)))))

(deftest runner-verified-race-withdraws-an-unneeded-request
  (let [src "(define passed (= receipt0 1))
             (define fast (network [s] (flow:await s (cell:reference receipt0) flow:id)))
             (define slow (network [s] (flow:await s (cell:reference receipt1) flow:id)))
             (define reroute
               (runner:make (network [s again]
                 (if (data:empty? (situation:facts (data:get s :situation)))
                   (then fast again) (verify (cell:reference passed))))))
             (define contest
               (search:connect (flow:begin (initial-situation (world:current)) (race slow reroute))))"
        owner (live/open! (world/source @runner-library "cancel.lain" src))]
    (try
      (let [[slow fast] (requests owner 'contest)
            done (:machine (live/submit! owner 'contest (assoc fast :value 1)))]
        (is (= :completed (:status done)))
        (is (= [true] (mapv :value (:answers done))))
        (is (empty? (flow/outstanding done)))
        (is (thrown? Exception (live/submit! owner 'contest (assoc slow :value 2)))))
      (finally (host/close! owner)))))
