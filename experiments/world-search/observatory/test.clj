(ns observatory.test
  (:require [clojure.string :as str]
            [clojure.test :refer [deftest is use-fixtures]]
            [observatory.agents :as agents]
            [observatory.controller :as controller]
            [observatory.engine :as engine]
            [observatory.isolate :as isolate]
            [observatory.main :as main]
            [observatory.scene :as scene]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.swe.graph :as graph]
            [observatory.trace :as trace]
            [propagators.compiler-2.runtime.operators.network-observation :as topology]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]
            [propagators.semantic-trace.capture :as capture]
            [search.adapter :as search]
            [lain-harness.completion :as completion]
            [world.primitives :as w]
            [world.program :as program]
            [world.situations :as sit]
            [world.source :as source])
  (:import [java.util.concurrent CountDownLatch TimeUnit]))

(def ^:dynamic *context* nil)
(use-fixtures :once
  (fn [tests]
    (let [p (isolate/open!)]
      (try (binding [*context* (assoc (controller/prepare) :worker p)] (tests))
           (finally (isolate/close! p))))))

(defn run [opts] (engine/execute (merge *context* opts)))
(defn eval-lain [src]
  (w/base (w/result (w/start (w/source (:library *context*) "test" src)) "test")))
(defn drain [cursor] (controller/drain cursor (fn [_ _]) (volatile! {:peak-futures 0 :peak-checkpoints 0})))

(deftest source-checkpoints
  (let [base (w/current (w/prepare))
        a (w/extend base (program/definition :define "add" "(network [x] (+ x 2))"))
        b (w/extend a (program/definition :rewrite "add" "(network [x] (* x 2))"))
        c (w/extend base {:op :load :source "(define bias 11)"})
        joined (source/join base b c)]
    (is (= [] (w/bindings base)))
    (is (= [7 10 21] [(w/evaluate a "(add 5)") (w/evaluate b "(add 5)") (w/evaluate joined "(+ bias (add 5))")]))
    (is (= [:define :rewrite] (mapv :op (w/diff base b))))
    (is (= 10 (w/evaluate (reduce w/extend base (w/diff base b)) "(add 5)")))
    (is (= :incompatible (source/join base a b)))
    (is (thrown? Exception (w/diff a c)))
    (is (thrown? Exception (w/extend a (program/definition :define "add" "1"))))
    (is (thrown? Exception (w/extend base (program/definition :rewrite "missing" "4"))))
    (is (= 42 (eval-lain "(world:evaluate (world:define (world:current) \"local-answer\" \"42\") \"local-answer\")")))))

(deftest source-evidence
  (let [root {:world (w/current (w/prepare)) :parent :none :action :initial}
        left (w/child root (program/definition :define "foo" "3"))
        right (w/child root (program/definition :define "bar" "4"))
        observation (w/observe (:world left) "foo")]
    (is (= 7 (w/evaluate (:world (sit/join root left right [observation])) "(+ foo bar)")))
    (is (= :incompatible (sit/join root left right [(assoc observation :value 5)])))))

(def prelude
  "(define ok (= receipt0 true))
   (define dev (agent :flash \"author\" (data:vector :implement :repair)))
   (define target (data:record :cell (cell:reference ok) :port (cell:reference receipt0)))
   (define ask-work (implement dev target))
   (define good (= 1 1))
   (define check (verify (cell:reference good)))
   (define start (initial-situation (world:current)))")

(defn begin [k]
  (drain (search/open-flow (:library *context*) (str prelude "(flow:begin start " k ")"))))

(deftest closures-and-suspension
  (let [c (begin "(race ask-work ask-work)")
        [r1 r2] (search/requests c)
        done (drain (search/resume c (assoc r2 :value true)))]
    (is (= 2 (count (search/requests c))))
    (is (= :completed (get-in done [:machine :status])))
    (is (= 1 (count (get-in done [:machine :answers]))))
    (is (empty? (search/requests done)))
    (doseq [r [r1 r2]] (is (thrown? Exception (search/resume done (assoc r :value true))))))
  (let [cursor (begin "(with-world (world:spawn (world:current)) ask-work)")
        resumed (drain (search/resume cursor (assoc (first (search/requests cursor)) :value true)))
        answer (get-in resumed [:machine :answers 0])]
    (is (true? (:value answer)))
    (is (empty? (:observations answer)))
    (is (= :pending (:status (w/observe (get-in answer [:situation :world]) "receipt0")))))
  (is (= :failed (get-in (begin "(race flow:id flow:id)") [:machine :status])))
  (is (= :budget (get-in (begin "(with-budget (data:record :calls 0) ask-work)") [:machine :failures 0 :status])))
  (is (= :budget (get-in (begin "(with-budget (data:record :steps 4) (repeat-until (cell:reference ok) flow:id))")
                        [:machine :failures 0 :status])))
  (is (= 1 (count (get-in (begin "(repeat-until (cell:reference good) ask-work)") [:machine :answers]))))
  (is (thrown? Exception (begin "(with-agent (agent :flash \"guest\" (data:vector :ask)) ask-work)")))
  (is (= 2 (count (get-in (begin "(any (data:vector check (with-world (world:current) check)))")
                          [:machine :answers]))))
  (let [m (:machine (begin "(either (memoize-by (data:vector) check)
                                    (then flow:id (then flow:id (memoize-by (data:vector) check))))"))]
    (is (= :completed (:status m)))
    (is (= 1 (count (:memo m))))
    (is (= [true true] (mapv :value (:answers m))))))

(deftest open-goal
  (let [c (begin "(then (network [s] (flow:return s
                 (goal (cell:reference ok) (data:vector (producer (cell:reference receipt0) ask-work)))))
                 (solve-unresolved :both))")
        req (first (search/requests c))]
    (is (= 1 (count (search/requests c))))
    (is (= :completed (get-in (drain (search/resume c (assoc req :value true))) [:machine :status])))))

(deftest isolation-and-contracts
  (let [request #(isolate/query! (:worker *context*) %)]
    (doseq [src ["(load-lain \"outside.lain\")"
                 "(load-primitive-environment foo)" "(define x (load-lain \"file\"))" "(define x"]]
      (is (string? (:error (request {:sources [src] :expressions ["1"]})))))
    (is (= [42] (:values (request {:sources ["(define helper (network [x] (* 2 x)))"]
                                  :expressions ["(helper 21)"]}))))
    (is (:error (request {:sources ["(define helper 1)" "(define helper 2)"] :expressions ["helper"]})))
    (is (:error (request {:sources ["(define other 3)"] :expressions ["helper"]}))))
  (let [job {:id "one" :needs [] :brief "job" :owns ["factorial"]}]
    (doseq [bad [[job job] [(assoc job :needs ["one"])] [(assoc job :needs ["other"])]
                 [(assoc job :id "architect")] [(assoc job :id "unsafe()")] [(assoc job :owns ["extra"])]]]
      (is (thrown? Exception (tasks/jobs tasks/synthesis bad))))))

(deftest team-and-computational-replay
  (let [fixture (agents/scripted tasks/expression :team)
        barrier (CountDownLatch. 3)
        invoke (fn [req]
                 (when (and (= :implement (:kind req)) (empty? (:needs (:job req))))
                   (.countDown barrier)
                   (when-not (.await barrier 4 TimeUnit/SECONDS) (throw (ex-info "no concurrency" {}))))
                 (assoc (fixture req) :thinking "private-thought" :api-key "test-secret"))
        file (java.io.File/createTempFile "observatory" ".jsonl")
        {:keys [status metrics events]} (trace/record! file #(run {:invoke invoke :sink %}))
        typed #(filter (fn [e] (= % (:type e))) events)
        retry (first (typed :backjump))
        recorded (trace/read-events file)
        replay (run {:invoke (agents/playback recorded) :mode :replay :trace? false})]
    (is (= :accepted status (:status replay)))
    (is (= [4 -9 72 13] (:held metrics) (get-in replay [:metrics :held])))
    (is (= [6 1 3 16] (mapv metrics [:calls :repairs :peak-requests :checks])))
    (is (= (range (count events)) (map :seq events)))
    (is (not (re-find #"private-thought|test-secret|NodeId" (slurp file))))
    (let [early (set (map :id (filter #(and (:pass %) (< (:seq %) (:seq retry))) (typed :checked))))]
      (is (= (filterv early ["digits" "symbols"]) (:retained retry))))
    (is (= ["arithmetic"] (map :id (remove :pass (typed :checked)))))
    (is (= (:world retry) (:parent (first (remove :pass (typed :checked))))))
    (is (= 4 (count (:support (first (typed :join))))))
    (is (seq (get-in (first (typed :checked)) [:scene :inner :nodes])))
    (is (seq (get-in (first (typed :join)) [:scene :edges])))
    (is (= :link (get-in (first (typed :plan)) [:layout :kind])))
    (is (nil? (main/compare-runs recorded (:events replay))))
    (is (thrown? Exception (main/compare-runs (pop recorded) (:events replay))))
    (.delete file)))

(defn independent-decoder
  "Hold the first request until an unrelated correction AND a repair have
   both started. A stage barrier or a wait in submission order times out."
  [sink]
  (let [release (promise)
        fixture (agents/scripted tasks/expression :team)
        invoke (fn [{:keys [id revision prompt] :as req}]
                 (cond
                   (= id "architect") {:source (tasks/resource "as-ready")}
                   (= id "digits") (if (deref release 12000 false)
                                     (fixture req) {:error :blocked-by-batch})
                   (and (= id "symbols") (= revision 1)) {:source "(define invalid"}
                   (= id "arithmetic")
                   (do (when (= revision 2) (deliver release true))
                       (if (str/includes? prompt "(define operator")
                         (fixture req) {:error :missing-source}))
                   :else (fixture req)))]
    (try (run {:invoke invoke :capacity 2 :sink sink})
         (finally (deliver release false)))))

(deftest dependency-release-and-replay
  (let [journal (java.io.File/createTempFile "graph" ".jsonl")
        {:keys [status metrics events]} (trace/record! journal independent-decoder)
        recorded (trace/read-events journal)
        admits (filterv #(= :admit (:type %)) events)
        calls (filter #(= :dispatch (:type %)) events)
        replay (run {:mode :replay :invoke (agents/playback recorded) :trace? false})
        position (fn [id type rev]
                   (:seq (first (filter #(= [id type rev] ((juxt :id :type :revision) %)) events))))]
    (is (= :accepted status (:status replay)))
    (is (= [4 -9 72 13] (:held metrics)))
    (is (= 2 (:peak-requests metrics)))
    (is (= 7 (count calls)))
    (is (= ["digits" "symbols"] (:admitted (first admits))))
    (is (= ["arithmetic" "interpreter"] (:blocked (first admits))))
    (is (every? #(<= (count (:admitted %)) (:slots %)) admits))
    (is (some #(and (= ["digits"] (:active %)) (= ["arithmetic"] (:admitted %))
                    (= ["symbols"] (:done %)) (= :repair (:phase %))) admits))
    (is (= 1 (count (filter #(= :rejected (:type %)) events))))
    (is (= 1 (:repairs metrics)))
    (is (= ["symbols"] (:retained (first (filter #(= :backjump (:type %)) events)))))
    (is (< (position "symbols" :checked 2) (position "arithmetic" :dispatch 1)
           (position "arithmetic" :dispatch 2) (position "digits" :reply 1)
           (position "interpreter" :dispatch 1)))
    (is (= 4 (count (:support (first (filter #(= :join (:type %)) events))))))
    (is (nil? (main/compare-runs recorded (:events replay))))
    (is (thrown? Exception (main/compare-runs
                             (assoc-in recorded [(:seq (first admits)) :admitted] ["arithmetic"])
                             (:events replay))))
    (.delete journal)))

(def winning-decoder
  "(define number
     (network [x]
       (if (= x 48) 0 (if (= x 49) 1 (if (= x 50) 2
       (if (= x 51) 3 (if (= x 52) 4 (if (= x 53) 5
       (if (= x 54) 6 (if (= x 55) 7 (if (= x 56) 8 9)))))))))))")

(defn competing-decoders
  "Drive actual worker notifications in a specified order. A returns a
   counterexample shared by C. B answers while A is repairing. Block the
   repair until interrupted so a wait for all authors cannot succeed."
  [sink trace?]
  (let [gates (zipmap ["offset" "count" "symbols" "table"] (repeatedly 4 promise))
        repaired (promise)
        cancelled (promise)
        finish (promise)
        script (agents/scripted tasks/expression :direct)
        submit agents/submit
        wait! (fn [p] (when-not (deref p 15000 false) (throw (ex-info "No concurrent progress" {}))))
        invalid {:source "(define number (network [x] (- x 47)))"}
        invoke (fn [{:keys [id revision prompt] :as req}]
                 (case id
                   "architect" {:source (tasks/resource "compete")}
                   "count" (do (wait! (gates "offset")) invalid)
                   "offset"
                   (if (= revision 1) invalid
                     (do
                       (deliver repaired (and (str/includes? prompt "Failed check for count")
                                              (str/includes? prompt "requests left")))
                       (try (wait! finish) invalid
                            (catch InterruptedException _ (deliver cancelled true) {:error :cancelled}))))
                   "table" (do (wait! repaired) {:source winning-decoder})
                   "interpreter" (if (and (str/includes? prompt winning-decoder)
                                          (not (str/includes? prompt (:source invalid))))
                                   (script req) {:error :missing-winner})
                   (script req)))
        observe (fn [e]
                  (sink e)
                  (when (= :reply (:type e))
                    (when-let [next-role ({"offset" "count" "count" "symbols" "symbols" "table"} (:id e))]
                      (wait! (gates next-role)))))]
    (try
      (with-redefs [agents/submit
                    (fn [invoke request notify]
                      (submit invoke request
                        (when notify
                          (fn [[id revision :as key] time]
                            (notify key time)
                            (when (and (= revision 1) (gates id)) (deliver (gates id) true))))))]
        (let [r (run {:invoke invoke :capacity 3 :sink observe :trace? trace?})]
          (assoc r :interrupted (deref cancelled 2000 false))))
      (finally (deliver finish true) (deliver repaired false)
               (doseq [p (vals gates)] (deliver p false))))))

(deftest race-at-one-port
  (let [file (java.io.File/createTempFile "race" ".jsonl")
        {:keys [status metrics events interrupted]} (trace/record! file #(competing-decoders % false))
        recorded (trace/read-events file)
        replay (run {:mode :replay :invoke (agents/playback recorded) :trace? false})
        typed (fn [kind] (filterv #(= kind (:type %)) events))
        admitted (typed :admit)
        promoted (first (typed :promote))
        reused (first (filter :reused (typed :checked)))]
    (is (= :accepted status (:status replay)))
    (is (= [8 2 1 3 16] (mapv metrics [:calls :backjumps :repairs :peak-requests :checks])))
    (is (= [4 -9 72 13] (:held metrics)))
    (is interrupted)
    (is (= ["offset" "table" "count"] (:admitted (first admitted))))
    (is (some #(and (= ["table"] (:queued %)) (= ["count"] (:held %))
                    (= ["arithmetic"] (:admitted %))) admitted))
    (is (= ["digits" "table" ["offset" "count"]] (mapv promoted [:id :winner :superseded])))
    (is (= ["offset"] (mapv :id (typed :retire))))
    (is (= ["offset" "count"] (mapv :id (typed :backjump))))
    (is (= {:id "offset" :revision 1} (:reused reused)))
    (is (= ["count"] (mapv :id (:support reused))))
    (is (= ["table"] (mapv :id (:support promoted))))
    (is (= ["arithmetic" "interpreter" "symbols" "table"] (mapv :id (:support (first (typed :join))))))
    (is (nil? (main/compare-runs recorded (:events replay))))
    (doseq [[e field value] [[promoted :winner "offset"] [reused :reused nil] [promoted :support []]
                             [(first (typed :retire)) :goal "symbols"]]]
      (is (thrown? Exception (main/compare-runs (assoc-in recorded [(:seq e) field] value)
                                                (:events replay)))))
    (.delete file)))

(deftest unavailable-author-and-queued-replies
  (let [plan "(define candidate (network [id]
                (job id (data:vector) (data:vector \"factorial\") \"Implement factorial.\")))
              (define accepted (compete \"factorial\" (candidate \"a\") (candidate \"b\")))"
        script (agents/scripted tasks/synthesis :team)
        run-pair (fn [reply]
                   (run {:task tasks/synthesis :trace? false :capacity 1
                         :invoke (fn [{:keys [id] :as req}]
                                   (case id "architect" {:source plan} "a" reply (script req)))}))
        failed (run-pair {:error :incomplete-reply})
        replay (run {:mode :replay :task tasks/synthesis :trace? false
                     :invoke (agents/playback (:events failed))})
        exhausted (run-pair {:source "(define invalid"})]
    (is (= :accepted (:status failed) (:status replay) (:status exhausted)))
    (is (nil? (main/compare-runs (:events failed) (:events replay))))
    (is (= ["a"] (mapv :id (filter #(= :unavailable (:type %)) (:events failed)))))
    (is (= ["b"] (mapv :id (filter #(= :checked (:type %)) (:events failed)))))
    (is (= 5 (get-in exhausted [:metrics :calls])))
    (is (some #(= ["a"] (:exhausted %)) (:events exhausted)))
    (is (= 0 (get-in exhausted [:metrics :backjumps]))))
  (let [queue (java.util.concurrent.LinkedBlockingQueue.)
        ctx {:elapsed (constantly 0) :queue queue}
        pending {"b" {:call [{:id "b" :revision 2} nil 1000]}}]
    (doseq [id [["a" 1] ["b" 1] ["b" 2]]] (.add queue [id 100]))
    (is (= ["b"] (#'engine/notifications ctx pending)))
    (is (= [(pending "b") 100] (#'engine/next-result! ctx pending queue nil)))
    (is (thrown? Exception (#'engine/notifications
                              (assoc ctx :recorded (volatile! [["a"]]) :expected (volatile! [])) pending)))))

(deftest competing-contracts
  (let [job {:id "goal" :owns ["factorial"] :needs [] :brief "same contract"}
        a (assoc job :id "a")
        b (assoc job :id "b")
        proposal #(assoc job :alternatives %)]
    (is (= [[(proposal [a b])]] (tasks/teams tasks/synthesis (proposal [a b]))))
    (doseq [xs [[a] [a a] [job b] [a (assoc b :needs ["goal"])]
                [a (assoc b :owns ["other"])] [a (assoc b :id "unsafe()")]
                [a (assoc b :priority {})] [a (proposal [a b])] [] nil]]
      (is (thrown? Exception (tasks/teams tasks/synthesis (proposal xs)))))
    (is (thrown? Exception (tasks/jobs tasks/synthesis (proposal [a b]))))
    (is (thrown? Exception (graph/validate (assoc (proposal [a b]) :owns ["patch"]) :explore)))))

(deftest team-policy-bounds
  (let [select (:select @(:team *context*))
        a {:role "a" :needs {} :kind "implement" :priority {:open 2 :repair 0}}
        b {:role "b" :needs {} :kind "implement" :priority {:open 1 :repair 1}}
        c {:role "c" :needs {"a" true "b" true} :kind "implement" :priority {:open 0}}
        ready (fn [xs done active width]
                (:admitted (select {:offers xs :done done :active active :capacity width})))]
    (is (= ["b"] (ready [a b c] {} [] 1)))
    (is (= ["a"] (ready [(assoc a :kind "repair") b c] {} [] 1)))
    (is (= [] (ready [a c] {} ["b"] 1)))
    (is (= [] (ready [c] {"a" true} [] 2)))
    (is (= ["c"] (ready [c] {"a" true "b" true} [] 2)))
    (is (= ["a" "b"] (ready [(dissoc a :priority) (dissoc b :priority)] {} [] 2)))
    (is (false? (tasks/priority? {:open 0 :verify -1 :repair 0})))
    (is (false? (tasks/priority? {:open 0})))))

(deftest errors-never-become-proofs
  (doseq [bad [{:error :transport-error} {:source ""} {:source "(define accepted 0)"}]]
    (let [r (run {:invoke (constantly bad)})]
      (is (= :stopped (:status r)))
      (is (not-any? #(#{:backjump :checked} (:type %)) (:events r)))))
  (let [script (agents/scripted tasks/synthesis :team)
        invoke (fn [req] (if (and (:job req) (= 1 (:revision req)))
                           {:source "(define unknown"} (script req)))
        r (run {:task tasks/synthesis :invoke invoke
                :attach-session! (fn [_] (throw (ex-info "View unavailable" {})))})]
    (is (= :accepted (:status r)))
    (is (= 1 (get-in r [:metrics :observer-errors])))
    (is (= 1 (count (filter #(= :rejected (:type %)) (:events r)))))
    (is (zero? (get-in r [:metrics :repairs]))))
  (let [task (assoc tasks/synthesis :held [["(factorial 6)" 721]])
        owner (atom nil)
        views (atom [])
        attach (fn [boundary]
                 (reset! owner boundary)
                 (let [off (host/observe! boundary :test
                                          #(swap! views conj (session/session-identity %)))]
                   (fn [] (off) (throw (ex-info "Reader disconnected" {})))))
        r (run {:task task :invoke (agents/scripted task :team) :attach-session! attach})]
    (is (= :stopped (:status r)))
    (is (= 1 (get-in r [:metrics :observer-errors])))
    (is (< 1 (count @views)))
    (is (apply = @views))
    (is (= :closed (host/lifecycle @owner)))
    (is (= :integration-failed (get-in r [:metrics :reason])))))

(defn early-interaction
  "Force progress in both directions. The symbol author waits for decoder
   repair. The repair cannot finish until the symbol check has passed."
  [sink trace?]
  (let [repairing (CountDownLatch. 1)
        independent (CountDownLatch. 1)
        script (agents/scripted tasks/assembly :team)
        prompt (atom nil)
        await! (fn [^CountDownLatch latch]
                 (when-not (.await latch 30 TimeUnit/SECONDS)
                   (throw (ex-info "Public verification barrier" {}))))
        invoke (fn [{:keys [id kind] :as req}]
                 (when (= id "symbols") (await! repairing))
                 (when (= kind :repair)
                   (reset! prompt (:prompt req))
                   (.countDown repairing)
                   (await! independent))
                 (script req))
        observe (fn [e]
                  (when (and (= :joint (:type e)) (= "operator-law" (:id e)) (:pass e))
                    (.countDown independent))
                  (sink e))]
    (try
      (assoc (run {:task tasks/assembly :invoke invoke :trace? trace? :sink observe})
             :repair-prompt @prompt)
      (finally (.countDown repairing) (.countDown independent)))))

(deftest public-interaction-recovery
  (let [file (java.io.File/createTempFile "assembly" ".jsonl")
        {:keys [status metrics events repair-prompt]} (trace/record! file #(early-interaction % false))
        typed #(filter (fn [e] (= % (:type e))) events)
        jump (first (typed :reopen))
        recorded (trace/read-events file)
        replay (run {:task tasks/assembly :invoke (agents/playback recorded) :mode :replay :trace? false})]
    (is (= :accepted status (:status replay)))
    (is (= [6 1 1 18 [4 -9 72 13]] (mapv metrics [:calls :repairs :backjumps :checks :held])))
    (is (every? :pass (typed :checked)))
    (is (= [["decode-and-add" false] ["operator-law" true] ["decode-and-add" true]]
           (mapv (juxt :id :pass) (typed :joint))))
    (is (= ["digits" "arithmetic"] (:involved jump)))
    (is (= ["digits" "interpreter" "decode-and-add"] (:invalidated jump)))
    (is (= ["arithmetic"] (:retained jump)))
    (is (= ["symbols" "interpreter"] (:deferred jump)))
    (is (= (:versions jump) (:versions (first (typed :joint)))))
    (is (not= (:versions jump) (:versions (last (typed :joint)))))
    (is (empty? (typed :recheck)))
    (is (empty? (typed :retire)))
    (is (= 1 (count (filter #(= "symbols" (:id %)) (typed :dispatch)))))
    (let [when-id (fn [kind id] (map :seq (filter #(= id (:id %)) (typed kind))))]
      (is (< (first (when-id :dispatch "symbols")) (:seq jump)
             (last (when-id :dispatch "digits")) (first (when-id :reply "symbols"))
             (first (when-id :joint "operator-law")) (last (when-id :reply "digits"))
             (last (when-id :joint "decode-and-add")) (first (when-id :dispatch "interpreter")))))
    (is (= ["digits"] (mapv :id (filter #(= :repair (:kind %)) (typed :dispatch)))))
    (is (= 6 (count (:support (first (typed :join))))))
    (is (str/includes? repair-prompt "decode-and-add (calculate (number 53) 1 4) returned 10, expected 9"))
    (is (str/includes? repair-prompt "(define calculate"))
    (is (not (str/includes? repair-prompt "(define operator")))
    (is (not (str/includes? repair-prompt "(interpret 57 45 53)")))
    (is (nil? (main/compare-runs recorded (:events replay))))
    (is (thrown? Exception (main/compare-runs (assoc-in recorded [(:seq jump) :versions] [])
                                               (:events replay))))
    (.delete file)))

(deftest pending-consumer-is-withdrawn
  ;; The symbol implementation can see the first decoder. Its original
  ;; ticket must die when that decoder loses support, even if it is running.
  (let [started (CountDownLatch. 1)
        cancelled (CountDownLatch. 1)
        script (agents/scripted tasks/assembly :team)
        plan (str/replace (tasks/resource "architect")
                          "(independent \"symbols\" \"operator\""
                          "(job \"symbols\" (data:vector \"digits\") (data:vector \"operator\")")
        input (atom nil)
        invoke (fn [{:keys [id revision prompt] :as req}]
                 (case id
                   "architect" {:source plan}
                   "arithmetic" (do (when-not (.await started 30 TimeUnit/SECONDS)
                                      (throw (ex-info "Dependent was not launched" {})))
                                    (script req))
                   "symbols" (if (= 1 revision)
                               (do (.countDown started)
                                   (try (.await cancelled 30 TimeUnit/SECONDS)
                                        (catch InterruptedException _ (.countDown cancelled)))
                                   {:source "(define operator (network [x] 999))"})
                               (do (reset! input prompt) (script req)))
                   (script req)))
        {:keys [status events]} (run {:task tasks/assembly :invoke invoke :trace? false})
        typed #(filter (fn [e] (= % (:type e))) events)]
    (is (= :accepted status))
    (is (.await cancelled 1 TimeUnit/SECONDS))
    (is (= [["symbols" 1 "withdrawn"]] (mapv (juxt :id :revision :cause) (typed :retire))))
    (is (= [2] (mapv :revision (filter #(= "symbols" (:id %)) (typed :checked)))))
    (is (str/includes? @input (get-in tasks/assembly [:ports "number" :source])))
    (is (not (str/includes? @input (get-in tasks/assembly [:ports "number" :bad]))))))

(deftest repeated-counterexample-and-dependent-repair
  ;; The same two source texts return twice. Rotate the pivot without
  ;; repeating the joint effect. Only changed inputs expose the consumer bug.
  (let [task (assoc tasks/assembly :relations [{:id "composed" :ports ["interpret"]
                                                :cases [["(interpret 53 43 52)" 9]]}])
        script (agents/scripted task :team)
        invoke (fn [{:keys [id revision] :as req}]
                 (cond
                   (and (= "digits" id) (= 2 revision)) (script (assoc req :revision 1))
                   (and (= "interpreter" id) (= 1 revision))
                   {:source "(define interpret (network [x y z]
                              (+ (- (number 53) 6) (calculate (number x) (operator y) (number z)))))"}
                   :else (script req)))
        {:keys [status events]} (run {:task task :invoke invoke :trace? false})
        typed #(filter (fn [e] (= % (:type e))) events)]
    (is (= :accepted status))
    (is (= [["digits" false] ["symbols" true] ["digits" true]]
           (mapv (juxt :pivot :reused) (typed :reopen))))
    (is (apply = (map :versions (typed :reopen))))
    (is (= ["composed" "composed"] (mapv :id (typed :joint))))
    (is (false? (:pass (last (typed :recheck)))))
    (is (= [true true false] (mapv #(boolean (:reused %)) (typed :recheck))))
    (is (= ["digits" "symbols" "digits" "interpreter"]
           (mapv :id (filter #(= :repair (:kind %)) (typed :dispatch)))))))

(deftest joint-failure-in-a-competition
  (let [task (-> tasks/fleet
                 (assoc-in [:ports "bikes" :bad] "(define bikes (network [n w] 4))")
                 (update-in [:ports "trikes"] dissoc :bad)
                 (assoc :relations [{:id "vehicle-count" :ports ["bikes" "trikes"]
                                     :cases [["(+ (bikes 5 12) (trikes 5 12))" 5]]}]))
        plan "(define a (job \"first\" (data:vector) (data:vector \"bikes\") \"Infer missing wheels.\"))
              (define b (job \"second\" (data:vector) (data:vector \"bikes\") \"Count extras.\"))
              (define c (job \"third\" (data:vector) (data:vector \"trikes\") \"Use a baseline.\"))
              (define accepted (all-goals (compete \"bicycles\" a b) c))"
        script (agents/scripted task :team)
        invoke (fn [req] (if (:job req) (script req) {:source plan}))
        {:keys [status events metrics]} (run {:task task :invoke invoke :trace? false})
        typed #(filter (fn [e] (= % (:type e))) events)]
    (is (= :accepted status))
    (is (= [7 17] (:held metrics)))
    (is (= ["bicycles" "bicycles"] (mapv :id (typed :promote))))
    (is (= [["bicycles" ["third"]]] (mapv (juxt :pivot :retained) (typed :reopen))))
    (is (= [false true] (mapv :pass (typed :joint))))
    (is (= 1 (count (filter #(= "third" (:id %)) (typed :dispatch)))))))

(deftest scene-uses-the-same-outer-scope
  (let [root (w/extend (w/current (w/prepare))
                       {:op :load :source "(define scale (network [x] (* 2 x)))
                                            (define doubled (scale 21))
                                            (define twice (network [x] (scale (scale x))))
                                            (define observed-result (+ doubled (twice 1)))"})
        network (w/network root)
        shot (topology/frozen-snapshot network)
        view #(select-keys (capture/scope % :root)
                           [:nodes :node-kinds :edges :semantic-capture/nested-scopes])]
    (is (not (identical? network (#'scene/outer-view network))))
    (doseq [label ["doubled" "observed-result"]]
      (let [id (w/cell-id root label)
            before (view (capture/capture-fragment shot {:root id}))
            after (view (#'scene/root-fragment shot network id))]
        (is (seq (:edges after)))
        (is (= before after))))))

(deftest projections
  (let [spec (eval-lain "(trace:project
                       (trace:filter (trace:combine (trace:goals \"accepted\") (trace:agents \"run\"))
                                     :id \"digits\") (data:vector :id :revision))")
        event {:type :reply :id "digits" :revision 2 :source "ignored"}]
    (is (= {:id "digits" :revision 2} (trace/project spec event)))
    (is (nil? (trace/project spec (assoc event :id "other"))))
    (is (nil? (trace/project spec (assoc event :type :step)))))
  (is (not (str/includes? (site/html [{:events [{:source "</script><script>prompt(1)</script>"}]}])
                          "</script><script>prompt"))))

(deftest live-transport-contract
  (let [requests (atom [])
        transport (fn [opts]
                    (is (= 120000 (:timeout-ms opts)))
                    (fn [{:keys [messages] :as request}]
                      (swap! requests conj request)
                      (let [prompt (:content (second messages))
                            job (cond (str/includes? prompt "(job ") nil
                                      (str/includes? prompt "(bikes n wheels)") {:owns ["bikes"]}
                                      :else {:owns ["trikes"]})]
                        {:kind :reply :finish-reason "stop" :usage {:total_tokens 17}
                         :thinking "private"
                         :text (if job (tasks/scripted tasks/fleet job (str/includes? prompt "Repair this"))
                                   (tasks/control-plan tasks/fleet :team))})))]
    (with-redefs [completion/completion-transport transport]
      (let [r (run {:task tasks/fleet :mode :live :invoke (agents/live)})]
        (is (= :accepted (:status r)))
        (is (= 4 (count @requests)))
        (is (= 68 (get-in r [:metrics :tokens])))
        (is (= 1 (get-in r [:metrics :repairs])))
        (is (every? #(= ["system" "user"] (mapv :role (:messages %))) @requests))
        (is (every? :deadline-at-ms @requests))
        (is (not (str/includes? (trace/encode (:events r)) "private"))))))
  (with-redefs [completion/completion-transport
                (fn [_] (constantly {:kind :reply :finish-reason "length" :text "(define x 2)"}))]
    (is (= :incomplete-reply (:error ((agents/live) {:prompt "test"}))))))

(deftest bounded-corrections
  (let [bad (fn [req]
              (if (:job req) {:source "(define extra 5)"}
                {:source (tasks/control-plan tasks/synthesis :team)}))
        r (run {:task tasks/synthesis :invoke bad})]
    (is (= :budget (get-in r [:metrics :reason])))
    (is (= 4 (get-in r [:metrics :calls])))
    (is (not-any? #(#{:checked :accepted :backjump} (:type %)) (:events r)))))

(deftest planner-lifetimes
  (let [opened (atom 0)
        closed (atom [])
        entered (promise)
        finish (promise)
        closed-first (promise)
        pool (isolate/pool 1 2)
        request #(isolate/pooled-query! pool %)]
    (with-redefs [isolate/open! #(swap! opened inc)
                  isolate/close! (fn [id]
                                   (swap! closed conj id)
                                   (when (= 1 id) (deliver closed-first true)))
                  isolate/query! (fn [id action]
                                   (case action
                                     :hold (do (deliver entered id) @finish)
                                     :fail (throw (ex-info "EOF" {}))
                                     :invalid nil
                                     {:id id}))]
      (is (zero? @opened))
      (let [slow (future (request :hold))]
        (try
          (is (= 1 (deref entered 3000 :timeout)))
          ;; Busy siblings never own the cache lock while waiting for a reply.
          (is (= {:answer {:id 2} :use 1} (deref (future (request :ok)) 3000 :timeout)))
          (is (= {:answer {:id 2} :use 2} (request :ok)))
          (is (= [2] @closed))
          (future-cancel slow)
          (is (= true (deref closed-first 3000 :timeout)))
          (is (thrown-with-msg? Exception #"EOF" (request :fail)))
          (is (thrown-with-msg? Exception #"Malformed" (request :invalid)))
          (is (= {:answer {:id 5} :use 1} (request :ok)))
          (finally (deliver finish {}) (isolate/shutdown! pool))))
      (is (thrown? InterruptedException (request :ok)))
      (isolate/shutdown! pool)
      (is (= [1 2 3 4 5] (sort @closed)))
      (let [left (isolate/pool 1 4)
            right (isolate/pool 1 4)]
        (is (= 6 (get-in (isolate/pooled-query! left :ok) [:answer :id])))
        (is (= 7 (get-in (isolate/pooled-query! right :ok) [:answer :id])))
        (isolate/shutdown! left)
        (is (= 2 (:use (isolate/pooled-query! right :ok))))
        (isolate/shutdown! right)
        (is (= [6 7] (take-last 2 @closed))))
      (let [p (isolate/pool 1 4)
            busy (promise)
            reply (promise)]
        (with-redefs [isolate/query! (fn [id action]
                                       (if (= :hold action) (do (deliver busy id) @reply)
                                         {:id id}))]
          (let [pending (future (isolate/pooled-query! p :hold))]
            (try
              (is (= 8 (deref busy 3000 :timeout)))
              (is (= 9 (get-in (isolate/pooled-query! p :ok) [:answer :id])))
              (isolate/shutdown! p)
              (is (= [8 9] (take-last 2 @closed)))
              (finally (deliver reply {})))
            (is (= 1 (:use (deref pending 3000 :timeout))))
            (is (nil? @p))
            (is (= 9 (count @closed)))))))
    (is (thrown? Exception (isolate/pool 4 8)))
    (is (thrown? Exception (isolate/pool 1 0)))))

(deftest reserved-planner
  (let [p (isolate/pool 1 2)
        closed (atom [])
        used (atom [])
        opened (atom 0)]
    (with-redefs [isolate/open! #(swap! opened inc)
                  isolate/close! #(swap! closed conj %)
                  isolate/query! (fn [id value] (swap! used conj value) {:id id})]
      (is (false? (isolate/reserve! (isolate/pool 0 1))))
      (is (true? (isolate/reserve! p)))
      (is (false? (isolate/reserve! p)))
      (is (= 1 @opened))
      (is (empty? @used))
      (is (= {:answer {:id 1} :reserved true :use 1} (isolate/pooled-query! p :first)))
      (is (false? (isolate/reserve! p)))
      (is (= {:answer {:id 1} :use 2} (isolate/pooled-query! p :second)))
      (is (= [:first :second] @used))
      (is (true? (isolate/reserve! p)))
      (isolate/shutdown! p)
      (is (false? (isolate/reserve! p)))
      (is (= [1 2] @closed))
      (let [another (isolate/pool 1 1)]
        (with-redefs [isolate/open! #(throw (java.io.IOException. "unavailable"))]
          (is (false? (isolate/reserve! another))))
        (is (= {:answer {:id 3} :use 1} (isolate/pooled-query! another :fallback)))
        (isolate/shutdown! another))))
  (let [lib (-> (:library *context*) (w/library "observatory/exploration.lain")
                controller/with-scheduling)
        lib (w/library lib "observatory/preparation.lain")
        src "(define reserve (schedule:reserve 750))
             (define early (schedule:preload reserve))
             (define twice (schedule:preload early))
             (define fleet (network [slots idle]
               (schedule:team (data:vector \"surveyor\") (data:record)
                 (data:record :actors slots :planner-idle idle))))
             (define timer (network [t] (data:get (data:get t :limits) :reserve-after-ms)))
             (define group (fleet 3 1))
             (define prepared? (network [t] (data:get (data:get t :limits) :prepare-planner)))
             (data:vector (timer (reserve group 1)) (timer (reserve group 0))
               (timer (reserve (fleet 1 1) 1)) (timer (reserve (fleet 3 0) 1))
               (timer (reserve (reserve group 1) 1))
               (timer (early group 1)) (prepared? (early group 1))
               (prepared? (early group 0)) (prepared? (early (fleet 1 1) 1))
               (prepared? (early (fleet 3 0) 1))
               (data:equal? (early group 1) (twice group 1)))"]
    (is (= [750 0 0 0 750 750 true :none :none :none true]
           (w/base (w/result (w/start (w/source lib "reserve" src)) "reserve"))))))

(deftest tool-room-before-reservation
  ;; The same one-member team can be observed before and after the
  ;; workspace limit arrives, independently of the process allowance.
  (let [lib (-> (:library *context*) (w/library "observatory/exploration.lain")
                controller/with-scheduling (w/library "observatory/preparation.lain")
                (w/library "observatory/tool-room.lain"))
        start (w/current (w/source lib "survey-tools"
                "(define limits 33)
                 (define idle false)
                 (define room false)
                 (define active false)
                 (define can-reserve false)
                 (define width 42)
                 (define maximum 42)
                 (define observers (data:vector \"surveyor\"))
                 (define team (schedule:team observers (data:record :rain \"surveyor\")
                               (data:record :actors 1 :agents 1 :planner-idle 1)))
                 (define expand (schedule:room-for-tools ceiling))
                 (define reserve (schedule:preload (schedule:reserve 750)))
                 (define equipped (expand (schedule:configure 1 team team)))
                 (define selected (reserve equipped allowance))
                 (define revoked (reserve selected 0))
                 (define bigger ((schedule:room-for-tools 6) equipped))
                 (define stable (data:equal? equipped (expand equipped)))"))
        ready (w/extend start (w/tell "ceiling" 3))
        ask (fn [world name] (:value (w/observe world name)))
        result (fn [world allowance]
                 (ask (w/extend world (w/tell "allowance" allowance)) "selected"))
        base (ask start "team")
        full (assoc-in base [:limits :reserve-after-ms] 0)
        larger (-> full (assoc-in [:limits :actors] 3) (assoc-in [:limits :authors] 1))]
    (is (= :pending (:status (w/observe start "equipped"))))
    (is (= :pending (:status (w/observe ready "selected"))))
    (is (= full (result (w/extend start (w/tell "ceiling" 1)) 1)))
    (is (= larger (result ready 0)))
    (is (= (update larger :limits assoc :prepare-planner true :reserve-after-ms 750)
           (result ready 1)))
    (let [permitted (w/extend ready (w/tell "allowance" 1))]
      (is (= (assoc-in larger [:limits :prepare-planner] false) (ask permitted "revoked")))
      (is (= [33 false false false false 42 42]
             (mapv #(ask permitted %) ["limits" "idle" "room" "active" "can-reserve" "width" "maximum"]))))
    (is (= (assoc-in (ask ready "equipped") [:limits :actors] 6) (ask ready "bigger")))
    (is (true? (ask ready "stable")))
    (is (= base (ask ready "team")))))

(deftest prepared-strategy-library
  ;; Claim immediately. Startup may still be in progress. A new world
  ;; cannot see a previous plan's bindings, even in a prepared process.
  (let [p (isolate/pool 1 3)
        ask #(isolate/pooled-query! p {:plan % :timed? true})]
    (try
      (is (isolate/reserve! p true))
      (let [one (ask "(define active 12) (define accepted active)")
            two (ask "(define accepted active)")
            three (ask "(define active 15) (define accepted active)")]
        (is (:reserved one))
        (is (pos? (:prepared-ns one)))
        (is (<= 0 (:startup-ns one)))
        (is (= 12 (get-in one [:answer :plan])))
        (is (get-in two [:answer :error]))
        (is (= 15 (get-in three [:answer :plan])))
        (is (= [0 0] (mapv :prepared-ns [two three])))
        (is (= [0 0] (mapv :startup-ns [two three])))
        (is (= #{:world :bindings :source :result} (set (keys (get-in one [:answer :phases-ns]))))))
      (finally (isolate/shutdown! p)))))

(deftest failed-planning-is-local
  (let [opened (atom 0)
        closed (atom [])
        responses [:worker-exited :worker-timeout]
        result #(graph/compile-plan "source" :revision [] {:checks 2})]
    (with-redefs [isolate/open! #(swap! opened inc)
                  isolate/close! #(swap! closed conj %)
                  isolate/query! (fn [id _]
                                   (if-let [reason (get responses (dec id))]
                                     (throw (ex-info "private failure" {:reason reason}))
                                     {:ranks [2 1] :actions [{:op :load :source "source"}]}))]
      (is (= {:error "Isolated planner exited"} (result)))
      (is (= {:error "Isolated planner timed out"} (result)))
      (is (= [2 1] (:ranks (result))))
      (is (= [1 2 3] @closed)))))

(deftest isolated-strategy-revisions
  (let [worker (:worker *context*)
        result (isolate/query! worker {:plan (tasks/resource "revise")})]
    (is (= [8 5 5 2] (:trials result)))
    (is (= ["mapper" "alternate"] (mapv :id (:plan result))))
    (is (= [:load :rewrite] (mapv :op (:retained result))))
    (let [plan "(define accepted (strategy:measure strategy:prior \"(width 4)\"))"]
      (is (= 4 (:plan (isolate/query! worker {:prior (:retained result) :plan plan}))))
      (doseq [prior [[{:op :load :source "(define x 1)" :ticket "unexpected"}]
                     [{:op :rewrite :name "absent" :source "true"}]
                     [{:op :load :source "(load-lain nope)"}]
                     (vec (repeat 17 {:op :load :source ""}))]]
        (is (:error (isolate/query! worker {:plan plan :prior prior})))))
    (let [plan "(define accepted (data:get strategy:observations :remaining))"]
      (is (= 3 (:plan (isolate/query! worker {:plan plan :observations {:remaining 3}}))))
      (is (:error (isolate/query! worker {:plan plan :observations {:remaining "(+ 1 1)"}})))
      (is (:error (isolate/query! worker {:plan plan :observations {:x/remaining 2}}))))
    ;; Planner names and child source must not enter the next world.
    (is (:error (isolate/query! worker {:plan "(define accepted best)"})))
    (is (:error (isolate/query! worker {:sources ["(define value 1)"]
                                        :expressions ["(width 2)"]})))
    (is (:error (isolate/query! worker
                   {:plan "(define accepted (strategy:fork strategy:root \"(load-lain nope)\"))"})))))

(deftest evidence-dependencies
  (let [worker (:worker *context*)
        plan (tasks/resource "upon-finding")
        query #(isolate/query! worker {:plan %})
        compiled (query plan)
        [editor mapper] (:plan compiled)
        expected {:roles ["mapper"] :on ["finding" "proposal"]}
        swap (str/replace plan "(schedule:by (schedule:upon edit \"mapper\" early) (schedule:fixed 0))"
                              "(schedule:upon (schedule:by edit (schedule:fixed 0)) \"mapper\" early)")]
    (is (not= swap plan))
    (is (= expected (:upon editor)))
    (is (= {:open 0 :verify 0 :repair 0} (:priority editor)))
    (is (= compiled (query swap)))
    (is (= [[mapper] [editor]] (:waves (graph/validate (:plan compiled) :explore))))
    (is (thrown? Exception (graph/validate [mapper editor] true)))
    (doseq [edge [(assoc expected :roles ["alien"]) (assoc expected :roles ["editor"])
                  (assoc expected :roles ["mapper" "editor"]) (assoc expected :on ["forged"])
                  (assoc expected :on []) (assoc expected :on ["finding" "finding"])
                  (assoc expected :since 0) (assoc expected :limit-ms 5)]]
      (is (thrown? Exception (graph/validate [mapper (assoc editor :upon edge)] :explore))))
    (is (thrown? Exception (graph/validate [mapper (assoc editor :needs ["mapper"])] :explore)))
    (is (thrown? Exception (graph/validate [(assoc mapper :needs ["editor"]) editor] :explore)))))

(deftest alternative-dependencies
  (let [worker (:worker *context*)
        plan (tasks/resource "upon-any")
        query #(isolate/query! worker {:plan %})
        compiled (query plan)
        [[mapper counter] repair] (:plan compiled)
        original "(schedule:upon-any edit providers useful)"
        single #(query (str/replace plan original %))]
    (is (nil? (:error compiled)))
    (is (= {:roles ["mapper" "counter"] :on ["finding" "proposal"]} (:upon repair)))
    (is (= [[mapper counter] [repair]] (:waves (graph/validate (:plan compiled) :explore))))
    (is (= (single "(schedule:upon edit \"mapper\" useful)")
           (single "(schedule:upon-any edit (data:vector \"mapper\") useful)")))
    (doseq [roles [[] ["mapper" "mapper"] ["mapper" "alien"] ["counter" "editor"]
                   ["mapper" "counter" "editor"]]]
      (is (thrown? Exception (graph/validate [mapper counter (assoc-in repair [:upon :roles] roles)] :explore))))
    (is (thrown? Exception (graph/validate [mapper counter (assoc repair :needs ["counter"])] :explore)))
    (is (thrown? Exception (graph/validate [mapper (assoc counter :needs ["editor"]) repair] :explore)))))

(deftest alternative-withdrawal
  (let [lib (w/library (:library *context*) "observatory/providers.lain")
        program "(flow:machine (data:record :next actor:withdraw-with-alternatives
                    :reducers (data:vector actor:reconsider)))"
        cut (search/prepare-query (search/open-flow lib program) :next)
        stations [{:id "west" :sources ["field"]}
                  {:id "east" :sources ["office"]}
                  {:id "forecast" :sources ["calibrate"] :providers ["west" "east"]}
                  {:id "broadcast" :sources ["forecast"]}]
        remove-role (fn [jobs role] (cut {:nodes jobs :target role}))
        lost (remove-role stations "field")
        partial (assoc-in stations [2 :providers] (get-in lost [:watches "forecast"]))
        consumed (update stations 2 dissoc :providers)]
    (is (= #{"field" "west"} (set (:roles lost))))
    (is (= {"forecast" ["east"]} (:watches lost)))
    (is (= #{"east" "forecast" "broadcast"} (set (:roles (remove-role partial "east")))))
    (is (= #{"calibrate" "forecast" "broadcast"} (set (:roles (remove-role stations "calibrate")))))
    (is (= {:roles ["east"] :watches {}} (remove-role consumed "east")))
    (is (= {"forecast" ["west"]} (:watches (remove-role stations "east"))))
    (is (= lost (remove-role stations "field")))))

(deftest late-experiment-binding
  ;; A weather station may sample with either instrument. The choice
  ;; arrives after the job and its consumers have been defined.
  (let [lib (w/library (:library *context*) "observatory/strategies.lain")
        input (w/current (w/source lib "instrument"
                "(define station (job \"survey\" (data:vector \"setup\") (data:vector \"evidence\") \"Measure wind\"))
                 (define gauge (schedule:using station \"fixed\"))
                 (define sample (schedule:using gauge receipt0))
                 (define forecast (job \"forecast\" (data:vector \"survey\") (data:vector \"patch\") \"Predict\"))
                 (define collection (all-goals sample forecast))"))
        root {:world input :parent :none :action :initial}
        observe #(w/observe (:world %) "collection")
        first-sample (w/child root (w/tell "receipt0" "cup"))
        later (w/child root (w/tell "receipt0" "sonic"))
        original (:value (w/observe input "station"))
        a (:value (observe first-sample))
        b (:value (observe later))]
    (is (= :pending (:status (observe root))))
    (is (= (assoc original :tool "cup") (first a)))
    (is (= (assoc original :tool "sonic") (first b)))
    (is (= (second a) (second b)))
    (is (not (sit/current? later (observe first-sample))))
    (is (= :incompatible (sit/join root first-sample later [(observe first-sample)])))
    (is (= :pending (:status (observe root))))
    (let [setup {:id "setup" :owns ["evidence-setup"] :needs [] :brief "Prepare"}
          good (conj a setup)]
      (is (= [[setup] [(first a)] [(second a)]] (:waves (graph/validate good :explore))))
      (doseq [bad [{:tool 8} {:tool "bad/name"} {:tool ""} {:owns ["probe"]}
                   {:priority {:open 0 :verify 0 :repair 0}}
                   {:upon {:roles ["setup"] :on ["trial"]}}]]
        (is (thrown? Exception (graph/validate (update good 0 merge bad) :explore))))
      (is (thrown? Exception (graph/validate (assoc (first a) :needs []) true))))))

(deftest assigning-instruments
  (let [lib (-> (:library *context*) (w/library "observatory/coordination.lain")
                (w/library "observatory/assignments.lain"))
        src "(define instrument:admit (network [s] (data:record :done (data:get s :acc))))
             (define instrument:allocate (actor:assign instrument:admit))
             (flow:machine (data:record :next instrument:allocate))"
        admit (search/prepare-query (search/open-flow lib src) :next)
        bindings [{:id "west" :tool "cup"} {:id "east" :tool "sonic"}]
        base {:effect :delegate :after :wait :instrument 42}
        args {:bindings bindings :grants ["sonic" "cup" "reserve"] :budget {:width 2 :trials 2}}
        assign (fn [action request] (admit {:context {:event request} :acc action}))]
    (is (= (assoc base :experiments bindings) (assign base args)))
    (is (= base (assign base (dissoc args :bindings :grants))))
    (is (= base (assign base (assoc args :bindings []))))
    (is (= {:effect :defer} (assign {:effect :defer} args)))
    (doseq [k [:trials :width]]
      (is (= :capacity (:effect (assign base (assoc-in args [:budget k] 1))))))
    (is (= :unbound (:effect (assign base (assoc args :grants ["sonic"])))))
    (is (= :unbound (:effect (assign base (assoc-in args [:bindings 1 :tool] "cup")))))))

(deftest grant-only-jobs
  (let [lib (-> (:library *context*) (w/library "observatory/coordination.lain")
                (w/library "observatory/grants.lain"))
        src "(define instruments-only? (network [e] (data:get e :restricted)))
             (define instrument:allocate (actor:require-tools instruments-only? actor:keep))
             (flow:machine (data:record :next instrument:allocate))"
        admit (search/prepare-query (search/open-flow lib src) :next)
        accept {:effect :delegate :after :wait}
        decide (fn [item event] (admit {:item item :context {:event event} :acc accept}))
        proposal {:kind "split"}
        compiled {:kind "compiled"}
        measured {:budget {:units 2} :restricted true}
        instruments [{:id "west" :tool "cup"} {:id "east" :tool "sonic"}]]
    (is (= {:effect :capacity :after :request} (decide proposal measured)))
    (is (= accept (decide (assoc proposal :grants ["cup"]) measured)))
    (is (= accept (decide proposal (assoc measured :restricted false))))
    (is (= accept (decide compiled (assoc measured :bindings instruments))))
    (is (= {:effect :unbound :after :request}
           (decide compiled (assoc measured :bindings (subvec instruments 1)))))
    (is (= accept (decide compiled (assoc measured :restricted false))))
    (is (= accept (decide compiled (assoc-in measured [:budget :units] 0)))))
  (let [checked #'graph/checked-plan
        reply {:plan [] :reused true}]
    (doseq [cached [true false]]
      (is (= {:waves []} (checked (assoc reply :reused cached) :explore {}))))
    (is (thrown? Exception (checked reply true {})))
    (doseq [invalid [{:plan []} (assoc reply :reused 1) (assoc reply :wake ["trial"])
                     (assoc reply :retained []) (assoc reply :continuation true)]]
      (is (thrown? Exception (checked invalid :explore {}))))))

(deftest late-model-capacity
  ;; A "saved" label by itself cannot bypass model admission. The Lain
  ;; application must still elect to invoke a network for this turn.
  ;; The caller and network deliberately share the name 'internal'.
  (let [base (w/current (w/source (w/library (:library *context*) "observatory/capacity.lain")
               "station-requests"
               "(define first-request (data:record :id 1 :briefing (data:record)))
                (define internal (data:record :continuation :invoke))
                (define callback (data:record :id 2 :briefing internal))
                (define fallback (data:record :id 3 :continuation \"saved\"
                                  :briefing (data:record :continuation :offer)))
                (define another-callback (data:record :id 4 :briefing internal))
                (define last-request (data:record :id 5 :briefing (data:record)))
                (define issued (data:vector first-request callback fallback another-callback last-request))
                (define selected (actor:charge-requests issued receipt0))
                (define accepted (data:column selected :id))
                (define empty-case (actor:charge-requests (data:vector) receipt0))"))
        with-slots #(w/extend base (w/tell "receipt0" %))]
    (is (= :pending (:status (w/observe base "accepted"))))
    (doseq [[slots ids] [[0 [2 4]] [1 [1 2 4]] [2 [1 2 3 4]] [3 [1 2 3 4 5]]]]
      (let [tip (with-slots slots)]
        (is (= ids (:value (w/observe tip "accepted"))))
        (is (= {:continuation :invoke} (:value (w/observe tip "internal"))))
        (is (= [] (:value (w/observe tip "empty-case"))))))))

(deftest choose-capacity-stage
  (let [base (w/current (w/source (w/library (:library *context*) "observatory/congestion.lain")
               "station-capacity"
               "(define select-turn (actor:when-crowded (network [x] 10) (network [x] 20)))
                (define saved 7)
                (define normal (data:record :role \"operator\"))
                (define alarm (data:record :role \"coast\" :continuation \"low-tide\"))
                (define requests (data:vector normal normal))
                (define mixed (data:vector normal alarm))
                (define test-turn (network [offers]
                   (define chosen (select-turn (data:record :offers offers :agents receipt0)))
                   (chosen true)))
                (define plain-turn (test-turn requests))
                (define mixed-turn (test-turn mixed))"))
        with-slots #(w/extend base (w/tell "receipt0" %))]
    (is (= :pending (:status (w/observe base "mixed-turn"))))
    (doseq [[slots expected] [[0 20] [1 20] [2 10] [3 10]]]
      (let [tip (with-slots slots)]
        (is (= 7 (:value (w/observe tip "saved"))))
        (is (= 10 (:value (w/observe tip "plain-turn"))))
        (is (= expected (:value (w/observe tip "mixed-turn"))))))))

(deftest late-wake-cost
  ;; Compare strategies in sibling situations. Both clocks are still
  ;; unknown when the survey policy is composed.
  (let [lib (w/library (:library *context*) "observatory/latency.lain")
        start (w/current (w/source lib "survey-cost"
                "(define open? (network [offer packet state] (data:get packet :open)))
                 (define costly? (network [sample] (< 100 (data:get sample :reply-ms))))
                 (define weather (actor:budgeted open? actor:cheaper?))
                 (define tides (actor:budgeted open? costly?))
                 (define station (data:record :open true))
                 (define offer (data:record :wake-cost
                    (data:record :reply-ms receipt0 :split-ms receipt1 :margin-ms 20)))
                 (define send-weather (weather offer station :none))
                 (define send-tides (tides offer station :none))
                 (define suspended (weather offer (data:record :open false) :none))
                 (define plain (weather (data:record) station :none))"))
        with-clock (fn [w k ms] (w/extend w (w/tell k ms)))
        early (with-clock start "receipt1" 60)
        value (fn [w name] (:value (w/observe w name)))
        clock #(with-clock early "receipt0" %)]
    (is (true? (value start "plain")))
    (is (= :pending (:status (w/observe early "send-weather"))))
    (is (false? (value (clock 79) "send-weather")))
    (is (false? (value (clock 80) "send-weather")))
    (is (true? (value (clock 81) "send-weather")))
    (is (false? (value (clock 81) "send-tides")))
    (is (true? (value (clock 101) "send-tides")))
    (is (false? (value (clock 101) "suspended")))
    (is (true? (value (-> start (with-clock "receipt0" 81) (with-clock "receipt1" 60))
                      "send-weather")))))

(deftest guide-at-delivery
  ;; A measurement and the operator's authorization can arrive in either
  ;; order, independently of the already prepared text.
  (let [lib (-> (:library *context*) (w/library "observatory/feedback.lain")
                (w/library "observatory/guide.lain"))
        start (w/current (w/source lib "field-guide"
                "(define always (guide:section \"site\" (data:record) \"Check the site\"))
                 (define alert (guide:section \"wind\" (data:record :high true :active true) \"Close intake\"))
                 (define backup (guide:section \"wind\" (data:record :active true) \"Observe only\"))
                 (define empty-guide (data:vector))
                 (define left-book (guide:join (guide:join always alert) backup))
                 (define right-book (guide:join always (guide:join alert backup)))
                 (define left-read (guide:reader (guide:join empty-guide left-book)))
                 (define right-read (guide:reader (guide:join right-book empty-guide)))
                 (define input-packet (data:record :active receipt0 :high receipt1))
                 (define first-result (left-read input-packet))
                 (define second-result (right-read input-packet))
                 (define alternate (guide:reader (guide:join backup left-book)))
                 (define third-result (alternate input-packet))"))
        root {:world start :action :initial :parent :none}
        tell #(w/child %1 (w/tell %2 %3))
        station (tell root "receipt0" true)
        high (tell station "receipt1" true)
        low (tell station "receipt1" false)
        late (tell (tell root "receipt1" true) "receipt0" true)
        idle (tell (tell root "receipt1" true) "receipt0" false)
        text #(mapv :text (:value (w/observe (:world %1) %2)))]
    (is (= :pending (:status (w/observe (:world station) "first-result"))))
    (doseq [tip [high low late idle]]
      (is (= (text tip "first-result") (text tip "second-result"))))
    (is (= ["Check the site" "Close intake"] (text high "first-result") (text late "first-result")))
    (is (= ["Check the site" "Observe only"] (text low "first-result")))
    (is (= ["Check the site"] (text idle "first-result")))
    (is (= ["Observe only" "Check the site"] (text late "third-result")))))

(deftest routing-by-view
  ;; The same saved network chooses from nested routes. Both observations
  ;; apply on a high gust, so reversing priority would choose the wrong job.
  (let [source "(define task (network [id] (job id (data:vector) (data:vector \"draft\") \"Forecast\")))
                (define accepted (task \"measure\"))
                (define wake-on (data:vector \"trial\"))
                (define wind (feed:matching (data:record :source \"wind\")))
                (define severe (feed:then wind (feed:matching (data:record :exit 1))))
                (define forecast (route:using wind (task \"predict\") \"model\"))
                (define plan (route:when severe (route:fixed (task \"warn\")) forecast))
                (define on-wake (route:resume plan (data:vector \"refutation\")))"
        invoke (fn [from code remaining]
                 (isolate/query! (:worker *context*)
                   {:plan source :origin {} :observations
                    {:trials-left remaining :timeline [{:source from :id 3 :ms 7 :kind "trial" :exit code}]}}))
        full (invoke "wind" 0 1)
        low (invoke "wind" 0 0)
        absent (invoke "rain" 0 1)
        urgent (invoke "wind" 1 1)]
    (is (= "warn" (get-in urgent [:plan :id])) (pr-str urgent))
    (is (= ["refutation"] (:wake urgent)))
    (is (= "predict" (get-in full [:plan :id]) (get-in absent [:plan :id])))
    (is (= "model" (get-in full [:plan :tool])))
    (is (= (:plan low) (:plan absent) (dissoc (:plan full) :tool)))))

(deftest late-trial-condition
  ;; A sensor can require a particular quality code. The policy, the
  ;; providers and the live sample arrive independently.
  (let [lib (-> (:library *context*) (w/library "observatory/strategies.lain")
                (w/library "observatory/notice.lain"))
        start (w/current (w/source lib "outcome"
                 "(define sensor (job \"report\" (data:vector) (data:vector \"draft\") \"Report\"))
                  (define edge (schedule:listen-for sensor (data:vector \"gauge\") (wake:exit receipt0)))
                  (define watch (data:put (data:get edge :upon) :since 2))
                  (define reading (network [i code] (data:record :id i :kind \"trial\" :source \"gauge\" :exit code)))
                  (define samples (data:vector (reading 2 2) (reading 3 1) (reading 4 0) (reading 5 receipt1)
                    (data:put (reading 6 0) :source \"other\") (data:record :id 7 :kind \"trial\" :source \"gauge\")))
                  (define observed (schedule:notice watch samples :waiting))
                  (define bounded (wake:bounded 80 \"gauge\" (wake:exit receipt0)))
                  (define revised (wake:matching (data:record :exit receipt0)
                                   (wake:bounded 80 \"gauge\" (wake:exit 9))))"))
        tip {:world start :action :initial :parent :none}
        view #(w/observe (:world %1) %2)
        input (w/child tip (w/tell "receipt1" 1))
        arm #(w/child %1 (w/tell "receipt0" %2))
        selected #(get-in (view % "observed") [:value :facts 0 :id])]
    (is (= :pending (:status (view input "observed"))))
    (is (= :pending (:status (view (arm tip 1) "observed"))))
    (is (= 4 (selected (arm input 0))))
    (is (= 5 (selected (arm input 1))))
    (is (= :waiting (:value (view (arm input 2) "observed"))))
    (is (= 5 (selected (w/child (arm tip 0) (w/tell "receipt1" 0)))))
    (is (= {:limit-ms 80 :drop "gauge" :on ["trial"] :match {:exit 1}}
           (:value (view (arm input 1) "bounded")) (:value (view (arm input 1) "revised"))))))

(deftest conditional-tool-plans
  (let [source (tasks/resource "hedge")
        query (fn [ms] (isolate/query! (:worker *context*)
                           {:plan source :observations {:remaining-ms ms}}))
        planned (fn [ms] (:waves (#'graph/checked-plan (query ms) :explore {})))
        [first-wave [fallback]] (planned 30000)
        candidate (fn [job] (graph/validate (conj first-wave job) :explore))]
    (is (= ["endpoint" "order"] (mapv :id first-wave)))
    (is (= {:on ["refutation"] :roles ["endpoint" "order"] :sample "trial" :grace-ms 10000}
           (:upon fallback)))
    (is (= (assoc-in fallback [:upon :grace-ms] 0) (get-in (planned 10000) [1 0])))
    (doseq [patch [{:grace-ms -1} {:grace-ms true} {:grace-ms 7200001}
                   {:sample "other"} {:sample 1} {:on []} {:on ["trial"] :match {:exit 256}}
                   {:roles ["order" "order"]} {:roles ["unknown"]} {:roles ["combine"]}]]
      (is (thrown? Exception (candidate (update fallback :upon merge patch)))))
    (is (thrown? Exception (candidate (dissoc fallback :tool))))
    (is (thrown? Exception (candidate (update fallback :upon dissoc :grace-ms))))
    (is (thrown? Exception (candidate (assoc fallback :needs ["endpoint"]))))
    (is (thrown? Exception (graph/validate
                            (assoc-in (conj first-wave fallback) [0 :needs] ["combine"]) :explore)))))

(deftest conditional-instruments
  ;; The same scheduler accepts unrelated measurements. A pending review
  ;; outlives its instrument, and a new reading cannot renew the clock.
  (let [lib (-> (:library *context*) controller/with-scheduling
                (w/library "observatory/feedback.lain") (w/library "observatory/gates.lain"))
        query (search/prepare-query
                (search/open-flow lib
                  "(define weigh (schedule:gates (feed:matching (data:record :kind \"reading\"))))
                   (flow:machine (data:record :next weigh :reducers (data:vector schedule:gate)))") :next)
        stations ["west" "east"]
        trigger {:on ["warning"] :roles stations :grace-ms 500 :sample "reading"}
        offer {:role "forecast" :gate trigger}
        first-row {:source "east" :kind "reading" :subject "x"}
        warning {:source "east" :kind "warning"}
        measurements [first-row (assoc first-row :source "west" :subject "y") warning]
        context {:checking {"y" true}}
        board {:done {"east" true "west" true}}
        call (fn [rows ms now jobs checking done]
               (let [facts (mapv #(assoc %1 :id %2) rows (iterate inc 1))]
                 (query {:context {:checking checking
                                   :board {:done done :inbox {:facts facts} :fact-ms ms :now-ms now}}
                         :acc {:held [] :gates [] :alarm-ms 0} :item jobs})))
        check (fn [rows ms now jobs] (call rows ms now jobs (:checking context) (:done board)))
        stamps [100 101 150]
        wait (check measurements stamps 151 [offer])
        status #(get-in % [:gates 0 :state])]
    (is (= [offer] (:held wait)))
    (is (= 200 (:alarm-ms wait)))
    (is (= [{:role "forecast" :state :waiting :sample 1 :facts [3] :grace-ms 50}] (:gates wait)))
    (is (= wait (check (conj measurements warning) (conj stamps 180) 199 [offer])))
    (is (= wait (check (conj measurements (assoc warning :source "north")) (conj stamps 181) 199 [offer])))
    (is (= :expired (status (check measurements stamps 200 [offer]))))
    (is (= :settled (status (call measurements stamps 151 [offer] {} (:done board)))))
    (is (= :waiting (status (call [] [] 0 [offer] {} {}))))
    (is (= :settled (status (call [] [] 0 [offer] {} (:done board)))))
    (let [full (check (conj measurements (assoc warning :source "west")) (conj stamps 200) 200 [offer])]
      (is (= :matched (status full)))
      (is (= [3 4] (get-in full [:gates 0 :facts])))
      (is (= [] (:held full)))
      (is (= 0 (:alarm-ms full))))
    (let [early (assoc-in offer [:gate :grace-ms] 2)
          phase (check measurements stamps 151 [offer early])]
      (is (= 152 (:alarm-ms phase)))
      (is (= [50 2] (mapv :grace-ms (:gates phase)))))
    ;; No prior sample. An open provider keeps the full cap alive, while
    ;; completed providers with no remaining readings settle immediately.
    (is (= 650 (:alarm-ms (call [warning] [150] 151 [offer] {} {"east" true}))))
    (is (= :settled (status (check [warning] [150] 151 [offer]))))
    (let [fixed (update offer :gate dissoc :sample)
          plain (check measurements stamps 151 [fixed])]
      (is (= 650 (:alarm-ms plain)))
      (is (= 0 (get-in plain [:gates 0 :sample])))
      (is (= :expired (status (check measurements stamps 650 [fixed])))))
    (is (= :expired (status (check measurements stamps 150 [(assoc-in offer [:gate :grace-ms] 0)]))))
    (is (= :waiting (status (call [(assoc first-row :exit 1 :kind "trial")] [9] 10
                                [(assoc offer :gate (assoc trigger :on ["trial"] :match {:exit 0}))] {} {}))))))

(deftest late-instrument-rule
  ;; Both policies receive the same prewired job and later bind a different
  ;; clock and set of providers. Only observe whole records at the output.
  (let [lib (w/library (:library *context*) "observatory/strategies.lain")
        input (w/current (w/source lib "conditional-forecast"
                "(define task (schedule:using
                    (job \"forecast\" (data:vector) (data:vector \"prediction\") \"Predict rain\") \"gauge\"))
                 (define trigger (schedule:hedge task (data:vector \"north\" receipt0)
                    (wake:events (data:vector \"warning\")) receipt1))
                 (define forecast (schedule:pace trigger \"reading\"))"))
        root {:world input :parent :none :action :initial}
        stage #(w/child root (w/tell "receipt0" %))
        east (stage "east")
        west (stage "west")
        branch #(w/child %1 (w/tell "receipt1" %2))
        output #(w/observe (:world %) "forecast")
        fast (branch east 0)
        slow (branch west 900)]
    (is (= :pending (:status (output root)) (:status (output west)) (:status (output east))))
    (doseq [[tip station cap] [[fast "east" 0] [slow "west" 900]]]
      (let [result (:value (output tip))]
        (is (= "gauge" (:tool result)))
        (is (= {:on ["warning"] :roles ["north" station] :grace-ms cap :sample "reading"}
               (:upon result)))))
    (is (= :pending (:status (output root)) (:status (output west)) (:status (output east))))
    (is (= :incompatible (sit/join root fast slow [(output fast)])))))

(deftest trial-condition-boundary
  (let [pool (isolate/pool 1 8)
        plan (fn [expr] (:result (graph/plan-effect pool
                 (str "(define accepted (job \"check\" (data:vector) (data:vector \"evidence\") \"Check\"))"
                      "(define wake-on " expr ")") :explore [] {})))]
    (try
      (is (= {:wake ["trial"] :match {:exit 0} :deadline {:drop "check" :limit-ms 5}}
             (dissoc (plan "(wake:bounded 5 \"check\" (wake:exit 0))") :waves)))
      (doseq [expr ["(wake:exit true)" "(wake:exit 256)" "(wake:exit -256)"
                    "(wake:matching (data:record :exit 1) (wake:events (data:vector \"finding\")))"
                    "(wake:matching (data:record :text \"x\") (wake:events (data:vector \"trial\")))"
                    "(wake:bounded 1 \"foreign\" (wake:exit 1))"]]
        (is (:error (plan expr)) expr))
      (finally (isolate/shutdown! pool)))))

(deftest late-dependency-predicate
  ;; A weather plan is already wired when the two situations choose
  ;; which observation releases the forecast. No planner export yet.
  (let [lib (w/library (:library *context*) "observatory/strategies.lain")
        input (w/current (w/source lib "late-edge"
                "(define forecast-job (job \"forecast\" (data:vector) (data:vector \"prediction\") \"Predict rain\"))
                 (define baseline-job (schedule:upon forecast-job \"old\" (wake:on \"proposal\")))
                 (define ranked-job (schedule:by baseline-job (schedule:fixed 1)))
                 (define selected-job (schedule:upon ranked-job \"survey\" (wake:on receipt0)))
                 (define condition0 (data:get selected-job :upon))
                 (define reporters (data:vector \"survey\" receipt1))
                 (define race-job (schedule:upon-any ranked-job reporters (wake:on receipt0)))
                 (define fixed-job (schedule:listen ranked-job reporters (data:vector receipt0)))
                 (define condition1 (data:get race-job :upon))"))
        root {:world input :parent :none :action :initial}
        observation #(w/observe (:world %) "condition0")
        now (w/child root (w/tell "receipt0" "finding"))
        later (w/child root (w/tell "receipt0" "accepted"))
        east (w/child now (w/tell "receipt1" "east"))
        west (w/child now (w/tell "receipt1" "west"))
        race #(w/observe (:world %) "condition1")]
    (is (= :pending (:status (race now))))
    (is (= {:roles ["survey" "east"] :on ["finding"]} (:value (race east))))
    (is (= {:roles ["survey" "west"] :on ["finding"]} (:value (race west))))
    (is (= :pending (:status (w/observe (:world now) "fixed-job"))))
    (doseq [tip [east west]]
      (is (= (:value (w/observe (:world tip) "race-job"))
             (:value (w/observe (:world tip) "fixed-job")))))
    (is (= :pending (:status (race now))))
    (is (= :pending (:status (observation root))))
    (is (= {:roles ["survey"] :on ["finding"]} (:value (observation now))))
    (is (= {:roles ["survey"] :on ["accepted"]} (:value (observation later))))
    (is (= 1 (get-in (w/observe (:world later) "selected-job") [:value :priority :verify])))
    (is (not (sit/current? later (observation now))))
    (is (= :incompatible (sit/join root now later [(observation now)])))
    (is (= :pending (:status (observation root))))))

(deftest projecting-event-rules
  ;; The same rules can be applied to an open-ended list or to the
  ;; fixed wire vocabulary. Both projections preserve declaration order.
  (let [worker (:worker *context*)
        project (fn [expr]
                  (isolate/query! worker
                    {:plan (str "(define rule " expr ")
                      (define kinds (data:vector \"finding\" \"proposal\" \"trial\" \"accepted\"
                        \"passed\" \"refutation\" \"rejected\" \"inconclusive\"))
                      (define accepted (data:vector (wake:project rule)
                        (wake:select rule kinds (data:vector))))")}))]
    (doseq [[expr expected]
            [["(network [event] false)" []]
             ["(network [event] true)" ["finding" "proposal" "trial" "accepted"
                                         "passed" "refutation" "rejected" "inconclusive"]]
             ["(wake:both (network [e] true)
                 (wake:either (wake:on \"inconclusive\") (wake:on \"finding\")))"
              ["finding" "inconclusive"]]]]
      (is (= [expected expected] (:plan (project expr)))))))

(deftest late-history-rule
  ;; A weather network is wired before the station name arrives.
  (let [lib (-> (:library *context*) (w/library "observatory/strategies.lain")
                (w/library "observatory/feedback.lain")
                (w/library "observatory/history.lain"))
        base (w/current (w/source lib "late-weather"
          "(define readings (data:vector
              (data:record :id 1 :source \"coast\" :kind \"fog\" :ms 6)
              (data:record :id 3 :source \"hill\" :kind \"rain\" :ms 8)
              (data:record :id 6 :source \"coast\" :kind \"rain\" :ms 14)))
           (define rain (event:kind \"rain\"))
           (define at-station (wake:both rain (event:from receipt0)))
           (define alarm (event:first at-station readings))
           (define at-place (feed:matching (data:record :source receipt0)))
           (define rain-only (feed:matching (data:record :kind \"rain\")))
           (define selected (event:via (feed:then at-place rain-only) readings))
           (define fallback (event:via (feed:combine at-place rain-only) readings))
           (define either-station (wake:either at-station (event:from \"hill\")))
           (define joint (event:first either-station readings))"))
        branch (memoize #(w/extend base (w/tell "receipt0" %)))
        result (fn [station name] (:value (w/observe (branch station) name)))]
    (is (= :pending (:status (w/observe base "alarm"))))
    (is (= 3 (result "hill" "alarm") (result "hill" "joint") (result "coast" "joint")))
    (is (= 6 (result "coast" "alarm")))
    (is (= :none (result "valley" "alarm")))
    (doseq [place ["hill" "coast" "valley"]]
      (is (= (result place "alarm") (result place "selected"))))
    (is (= 1 (result "coast" "fallback")))
    (is (= 3 (result "valley" "fallback")))
    (is (= :pending (:status (w/observe base "selected"))))
    (is (= :pending (:status (w/observe base "alarm"))))))

(deftest views-in-child-worlds
  (let [worker (:worker *context*)
        plan "(define news (feed:matching (data:record :kind \"finding\")))
              (define fastest (event:via news strategy:events))
              (define latest (event:via (feed:then news (feed:highest :ms)) strategy:events))
              (define missing (event:via feed:none strategy:events))
              (define accepted (data:vector fastest latest missing))"
        timeline [{:id 2 :kind "proposal" :source "north" :ms 4}
                  {:id 6 :kind "finding" :source "south" :ms 5}
                  {:id 7 :kind "finding" :source "south" :ms 20}]
        answer #(isolate/query! worker {:plan plan :observations {:timeline %}})]
    (is (= [6 7 :none] (:plan (answer timeline))))
    (is (= [6 6 :none] (:plan (answer (assoc-in timeline [2 :ms] 5)))))
    (is (= [:none :none :none] (:plan (answer [(first timeline)]))))
    (is (:error (isolate/query! worker {:plan "(define accepted strategy:events)"})))
    (is (:error (isolate/query! worker {:sources ["(define x 1)"] :expressions ["feed:none"]})))))

(deftest measured-split-margin
  (let [worker (:worker *context*)
        prior [{:op :load :source "(define pick (network [x] \"west\"))"}]
        rows [{:source "implement/confirm-east" :kind "finding" :ms 60 :id 6}
              {:source "implement/confirm-west" :kind "finding" :ms 100 :id 8}]
        choose (fn [ms]
                 (isolate/query! worker {:plan (tasks/resource "refine-route") :prior prior
                                         :observations {:timeline rows :last-split-ms ms}}))
        cheaper (choose 39)
        tie (choose 40)
        dearer (choose 41)]
    (is (= [8 6] (:inputs cheaper) (:inputs tie) (:inputs dearer)))
    (is (= "apply-east" (get-in cheaper [:plan :id])))
    (is (= [:load :rewrite] (mapv :op (:retained cheaper))))
    (is (= "apply-west" (get-in tie [:plan :id]) (get-in dearer [:plan :id])))
    (is (= prior (:retained tie) (:retained dearer)))))

(deftest late-survey-continuation
  ;; The site choice is lexical. The number of instruments and their
  ;; measurements arrive only after the station has been dispatched.
  (let [worker (:worker *context*)
        plan "(define station (data:get strategy:observations :station))
              (define accepted (job \"survey\" (data:vector) (data:vector \"evidence\") \"Measure wind\"))
              (define wake-on (data:vector \"trial\"))
              (define labels (data:vector \"west\" \"east\"))
              (define on-wake
                (network [events now]
                  (define prepare (if (< 0 (data:get now :instruments))
                                    schedule:using (network [task label] task)))
                  (define forecast (job (data:get labels station) (data:vector)
                                    (data:vector \"draft\") (data:get (data:first events) :source)))
                  (strategy:continue (prepare forecast \"gauge\") (data:vector))))"
        request {:plan plan :observations {:station 1}}
        fresh {:station 0 :instruments 1
               :timeline [{:source "wind" :kind "trial" :id 3 :ms 40}]}
        resume (assoc request :origin (:observations request) :observations fresh)
        ask #(isolate/query! worker %)
        first-plan (ask request)
        warm (ask resume)
        rebuilt (ask resume)]
    (is (true? (:continuation first-plan)))
    (is (= "survey" (get-in first-plan [:plan :id])))
    (is (true? (:reused warm)))
    (is (false? (:reused rebuilt)))
    (is (= (dissoc warm :reused) (dissoc rebuilt :reused)))
    (is (= {:id "east" :needs [] :owns ["draft"] :tool "gauge" :brief "wind"} (:plan warm)))
    (is (nil? (get-in (ask (assoc-in resume [:observations :instruments] 0)) [:plan :tool])))
    (is (= first-plan (ask request)))
    (let [other (ask (assoc-in resume [:origin :station] 0))]
      (is (false? (:reused other)))
      (is (= "west" (get-in other [:plan :id]))))
    (is (:error (ask (assoc-in resume [:observations :timeline 0 :source] "bad\""))))
    (doseq [exit [false 256 -256 "0" nil 0.1]]
      (is (:error (ask (assoc-in resume [:observations :timeline 0 :exit] exit)))))
    (is (:error (ask (update-in resume [:observations :timeline 0] assoc :kind "finding" :exit 0))))
    (is (= (:plan rebuilt) (:plan (ask (assoc-in resume [:observations :timeline 0 :exit] -9)))))
    (is (:error (ask {:plan "(define accepted 3) (define on-wake true)"})))
    (is (:error (ask {:plan "(define accepted station)"})))))

(deftest recursive-policy-repair
  (let [source (str/replace (tasks/resource "remember") "reuse-grants false" "reuse-grants true")
        packet (fn [id actor slots]
                 {:actors-left slots :trials-left slots
                  :timeline [{:kind "refutation" :source (str "solver/" actor) :ms 100 :id id}]})
        start {}
        first-failure (packet 3 "plus" 2)
        second-failure (packet 7 "minus" 1)
        ask (fn [path observations]
              (isolate/query! (:worker *context*)
                (cond-> {:plan source :observations observations} path (assoc :origin path))))
        checked #'graph/checked-plan
        initial (ask nil start)
        first-edit (ask [start] first-failure)
        second-edit (ask [start first-failure] second-failure)
        restored (ask [start first-failure] second-failure)]
    (is (= ["plus" "minus" "distance"] (mapv #(get-in % [:plan :tool]) [initial first-edit second-edit])))
    (is (every? :reused [first-edit second-edit]))
    (is (= restored (assoc second-edit :reused false)))
    (is (= 7 (:basis (checked restored :explore second-failure))))
    (is (thrown? Exception (checked restored :explore first-failure)))
    (let [empty-menu (ask [start first-failure second-failure] (packet 11 "distance" 1))]
      (is (= [] (:plan empty-menu)))
      (is (= 7 (count (:retained empty-menu))))
      (is (= 11 (:basis empty-menu)))
      (is (not (:continuation empty-menu))))
    (doseq [field [:trials-left :actors-left]]
      (let [result (ask [start] (assoc first-failure field 0))]
        (is (= [] (:plan result)))
        (is (= (:retained first-edit) (:retained result)))
        (is (= 3 (:basis result)))))
    (is (= {:plan [] :reused false}
           (ask [start first-failure] (packet 8 "plus" 1))))))

(deftest learning-from-a-group
  (let [ask #(isolate/query! (:worker *context*) %)
        source (tasks/resource "combine")
        start {:plan source :observations {}}
        row (fn [id role] {:kind "refutation" :source (str "solver/" role) :ms (* 10 id) :id id})
        a (row 2 "endpoint")
        b (row 4 "order")
        history [a (row 3 "other") b (row 5 "endpoint")]
        packet (fn [rows] {:timeline rows :actors-left 1 :trials-left 1})
        wake (fn [observations] (ask (assoc start :origin {} :observations observations)))
        probe (fn [state]
                (:plan (ask {:prior (:retained state)
                             :plan "(define accepted (data:vector
                               (strategy:measure strategy:prior \"(eligible-edit (data:record :goal :length :edit :endpoint))\")
                               (strategy:measure strategy:prior \"(eligible-edit (data:record :goal :length :edit :order))\")
                               (strategy:measure strategy:prior \"(eligible-edit (data:record :goal :cost :edit :order))\")
                               (strategy:measure strategy:prior \"(eligible-edit (data:record :goal :length :edit :both))\")))"})))
        checked #'graph/checked-plan]
    (is (= ["endpoint" "order"] (mapv :tool (:plan (ask start)))))
    (let [batch (wake (packet history))
          cold (wake (packet history))
          first-only (wake (packet [a]))
          second-only (wake (packet [b]))]
      (is (:reused batch))
      (is (= cold (assoc batch :reused false)))
      (is (= [2 4] (:basis batch)))
      (is (= [2 4] (:basis (checked batch :explore (packet history)))))
      (is (= "combine" (get-in batch [:plan :tool])))
      (is (= [false false true true] (probe batch)))
      (is (= [false true true true] (probe first-only)))
      (is (= [true false true true] (probe second-only)))
      (is (= 2 (:basis first-only)))
      (is (= 4 (:basis second-only)))
      (is (= [false false true true]
             (probe (wake (packet [(row 2 "order") (row 4 "endpoint")])))))
      (doseq [key [:actors-left :trials-left]]
        (let [result (wake (assoc (packet history) key 0))]
          (is (= [] (:plan result)))
          (is (= (:retained batch) (:retained result)))
          (is (= [2 4] (:basis (checked result :explore (packet history)))))))
      (doseq [ids [[] [2] [2 2] [2 6] [2 false] [2 4.0] [2 [4]]]]
        (is (thrown? Exception (checked (assoc batch :basis ids) :explore (packet history)))))
      (doseq [facts [(packet [(row 1 "other")]) (packet [(assoc a :kind "proposal")]) {}]]
        (is (= {:plan [] :reused false} (wake facts)))))))

(deftest serial-group-history
  ;; Rebuild the second continuation with both failures in its packet.
  ;; The rejected endpoint stays learned but is not wrapped a second time.
  (let [ask #(isolate/query! (:worker *context*) %)
        plan (str/replace (tasks/resource "combine") "(define parallel true)" "(define parallel false)")
        row (fn [id role] {:kind "refutation" :source (str "solver/" role) :ms (* 10 id) :id id})
        a (row 2 "endpoint")
        b (row 5 "order")
        packet (fn [rows] {:timeline rows :actors-left 3 :trials-left 3})
        input (packet [a])
        history [{} input]
        start {:plan plan :observations {}}
        wake (fn [rows] (ask (assoc start :origin history :observations (packet rows))))]
    (is (= "endpoint" (get-in (ask start) [:plan :tool])))
    (let [first-change (ask (assoc start :origin {} :observations input))
          second-change (wake [a b])
          cold (wake [a b])]
      (is (= "order" (get-in first-change [:plan :tool])))
      (is (= 2 (:basis first-change)))
      (is (:continuation first-change))
      (is (= "combine" (get-in second-change [:plan :tool])))
      (is (= 5 (:basis second-change)))
      (is (= 5 (count (:retained second-change))))
      (is (= (:retained first-change) (take 3 (:retained second-change))))
      (is (= (assoc second-change :reused false) cold))
      (is (= {:plan [] :reused false} (wake [a]))))))

(deftest continued-watches
  (let [ask #(isolate/query! (:worker *context*) %)
        plan (str/replace (tasks/resource "combine") "(define wait-for-peer false)" "(define wait-for-peer true)")
        row (fn [id role] {:kind "refutation" :source (str "solver/" role) :ms (* 10 id) :id id})
        a (row 2 "endpoint")
        b (row 5 "order")
        start {:plan plan :observations {}}
        input {:timeline [a] :actors-left 3 :trials-left 3}
        wake (fn [cursor] (ask (assoc start :origin [{} input]
                                      :observations (assoc input :timeline [a b] :observed-through cursor))))
        checked #'graph/checked-plan]
    (is (= ["endpoint" "order"] (mapv :tool (:plan (ask start)))))
    (let [wait (ask (assoc start :origin {} :observations input))
          next (wake 2)]
      (is (= {:waves [] :carry ["order"] :wake ["refutation"] :continuation true :basis 2}
             (dissoc (checked wait :explore input) :retained)))
      (is (= "combine" (get-in next [:plan :tool])))
      (is (= 5 (:basis next) (count (:retained next))))
      (is (= (:retained wait) (take 3 (:retained next))))
      (is (= (assoc next :reused false) (wake 2)))
      (is (= {:plan [] :reused false} (wake 5)))
      (is (= [2 5] (:basis (ask (assoc start :origin {} :observations (assoc input :timeline [a b]))))))
      (let [bounded (assoc wait :wake {:on ["trial"] :drop "order" :limit-ms 5})]
        (is (= {:drop "order" :limit-ms 5} (:deadline (checked bounded :explore input))))
        (is (thrown? Exception (checked (assoc-in bounded [:wake :drop] "absent") :explore input))))
      (doseq [changed [{:carry []} {:carry ["order" "order"]} {:carry [1]} {:carry ["solver/order"]}
                       {:wake false} {:wake []} {:wake ["absent"]} {:continuation false}
                       {:reused nil} {:basis 5} {:inputs []}]]
        (is (thrown? Exception (checked (merge wait changed) :explore input)))))))

(deftest continuing-weather-observations
  ;; Add an independent instrument while waiting for the second station.
  ;; The same saved plan can react differently when the last input changes.
  (let [source "(define station (network [name]
                   (job name (data:vector) (data:vector \"evidence\") \"Survey\")))
                (define accepted (all-goals (station \"east\")
                   (job \"west\" (data:vector) (data:vector \"draft\") \"Survey\")))
                (define wake-on (data:vector \"trial\"))
                (define on-wake
                  (network [rows budget]
                    (define peer (if (= \"east\" (data:get (data:first rows) :source))
                                   \"west\" \"east\"))
                    (define sample (network [events allowance]
                      (if (= peer (data:get (data:first (data:reverse events)) :source))
                        (strategy:continue (station \"forecast\") wake-on)
                        strategy:yield)))
                    (strategy:carry (data:vector peer)
                      (strategy:then (strategy:continue (station \"gauge\")
                        (wake:bounded 50 peer (wake:exit 0))) sample))))"
        reading (fn [id role] {:source role :kind "trial" :id id :ms (* 20 id) :exit 0})
        snapshot (fn [station] {:timeline [(reading 1 station)]})
        ask #(isolate/query! (:worker *context*) %)
        input {:plan source :observations {}}
        start (fn [station] (ask (assoc input :origin {} :observations (snapshot station))))
        finish (fn [station next]
                 (ask (assoc input :origin [{} (snapshot station)]
                             :observations {:observed-through 1
                                            :timeline [(reading 1 station) (reading 2 next)]})))]
    (is (:continuation (ask input)))
    (let [mixed (#'graph/checked-plan (start "east") :explore (snapshot "east"))]
      (is (= ["west"] (:carry mixed)))
      (is (= "gauge" (get-in mixed [:waves 0 0 :id])))
      (is (= {:limit-ms 50 :drop "west"} (:deadline mixed)))
      (is (= {:exit 0} (:match mixed))))
    (let [warm (finish "east" "west")]
      (is (:reused warm))
      (is (= "forecast" (get-in warm [:plan :id])))
      (is (= (assoc warm :reused false) (finish "east" "west"))))
    (is (= ["east"] (:carry (start "west"))))
    (is (= [] (:plan (finish "west" "gauge"))))))

(deftest late-group-view
  ;; The same ordered view can describe observations from another domain.
  ;; The order changes the composition. Duplicate IDs count only once.
  (let [ask #(isolate/query! (:worker *context*) %)
        plan "(define station (strategy:fork strategy:prior
                \"(define reading 1) (define prior-reading 0)\"))
              (define accepted 0)
              (define wake-on (data:vector \"trial\"))
              (define on-wake
                (strategy:learn-each station
                  (network [rows] (data:concat (data:reverse rows) rows))
                  (network [s row budget]
                    (strategy:wrap s \"reading\" \"prior-reading\"
                      (if (= (data:get row :exit) 1) \"(+ prior-reading 1)\" \"(* prior-reading 3)\")))
                  (network [s selected budget]
                    (data:record :plan (data:vector (strategy:measure s \"reading\")
                                                   (data:column selected :id))))))"
        a {:id 1 :ms 10 :kind "trial" :source "north" :exit 1}
        b {:id 2 :ms 20 :kind "trial" :source "west" :exit 2}
        run (fn [rows] (ask {:plan plan :origin {} :observations {:timeline rows}}))]
    (is (= [4 [2 1]] (:plan (run [a b]))))
    (is (= [6 [2 1]] (:plan (run [(assoc a :exit 2) (assoc b :exit 1)]))))
    (is (= [2 1] (:basis (run [a b]))))))

(deftest remembered-restrictions
  ;; The same bus serves two cities. A closure in the first must leave
  ;; the second route available, even after another policy revision.
  (let [ask #(isolate/query! (:worker *context*) %)
        seed "(define old-rule :none) (define may-use (network [option] true))"
        src (fn [bus]
              (str "(define routes "
                   (if (= bus 2) (str "(strategy:fork strategy:prior " (pr-str seed) ")") "strategy:prior")
                   ")
                     (define accepted (data:vector
                       (strategy:measure routes \"(may-use (data:record :city 1 :bus 2 :day 1))\")
                       (strategy:measure routes \"(may-use (data:record :city 1 :bus 3 :day 1))\")
                       (strategy:measure routes \"(may-use (data:record :city 2 :bus 3 :day 1))\")))
                     (define wake-on (data:vector \"refutation\"))
                     (define on-wake (strategy:learn routes
                       (feed:matching (data:record :source \"north\" :kind \"refutation\"))
                       (network [current signal budget]
                         (if (= 0 (data:get budget :closures)) :none
                           (strategy:wrap current \"may-use\" \"old-rule\"
                             \"(strategy:except old-rule (data:record :city 1 :bus " bus "))\")))))"))
        event {:kind "refutation" :source "north" :ms 52 :id 3}
        first-plan {:plan (src 2) :observations {}}
        wake (fn [q row n] (ask (assoc q :origin {} :observations {:timeline [row] :closures n})))
        checked #'graph/checked-plan]
    (is (= [true true true] (:plan (ask first-plan))))
    (let [first-change (wake first-plan event 1)
          next-plan {:plan (src 3) :prior (:retained first-change) :observations {}}
          second-start (ask next-plan)
          second-change (wake next-plan event 1)
          rebuilt (wake next-plan event 1)]
      (is (:reused first-change))
      (is (= [false true true] (:plan second-start)))
      (is (= rebuilt (assoc second-change :reused false)))
      (is (= 3 (:basis second-change)))
      (is (= [:load :rewrite :rewrite :rewrite :rewrite] (mapv :op (:retained second-change))))
      (is (= [false false true] (:plan (ask (assoc next-plan :prior (:retained second-change))))))
      (is (= [false true true] (:plan (ask next-plan))))
      (is (= {:plan [] :reused true} (wake next-plan event 0)))
      (is (= {:plan [] :reused false} (wake next-plan (assoc event :source "south") 1)))
      (is (= {:plan [] :reused false} (wake next-plan (assoc event :kind "proposal") 1)))
      (is (= {:waves [] :retained (:retained first-change) :basis 3}
             (checked first-change :explore {:timeline [event]})))
      (doseq [invalid [(assoc first-change :basis 4) (assoc first-change :basis true)
                       (assoc first-change :retained []) (dissoc first-change :basis)
                       (dissoc first-change :reused) (assoc first-change :wake [])
                       (assoc first-change :continuation true) (assoc first-change :inputs [3 3])]]
        (is (thrown? Exception (checked invalid :explore {:timeline [event]}))))
      (is (thrown? Exception (checked first-change true {:timeline [event]})))
      (is (thrown? Exception (checked first-change :explore {}))))
    (is (str/includes? (:error (ask {:plan "(define branch 1) (define accepted branch)"})) "branch"))))

(deftest choosing-observations
  ;; These outcomes become available only when the measurement policy
  ;; runs. A station with no prediction cannot be counted against a rival.
  (let [ask (fn [text] (isolate/query! (:worker *context*) {:plan text :observations {}}))
        stations "(define mild (strategy:fork strategy:prior
                    \"(define wind 5) (define cloud 0) (define pressure 1)\"))
                  (define cold (strategy:revise mild \"wind\" \"10\"))
                  (define storm (strategy:revise cold \"wind\" \"20\"))
                  (define missing (strategy:revise cold \"wind\" \":none\"))
                  (define group (data:vector mild cold storm missing))"
        trial (fn [expr] (:plan (ask (str stations "(define accepted " expr ")"))))]
    (is (= {:costs [4 2] :selected "wind" :cost 2 :unused ["cloud"]}
           (trial "(probe:next group (data:vector \"cloud\" \"wind\" \"wind\"))")))
    (is (= {:costs [2] :selected :none :cost 2 :unused ["wind"]}
           (trial "(probe:next (data:vector mild missing) (data:vector \"wind\"))")))
    (let [source (str stations
                   "(define accepted (data:vector)) (define wake-on (data:vector \"trial\"))
                    (define compare-wind (strategy:expected (network [row] \"wind\") :exit))
                    (define on-wake (network [events budget]
                      (strategy:report strategy:yield ((strategy:screen compare-wind) group events))))")
          answer (isolate/query! (:worker *context*) {:plan source :origin {} :observations
                       {:timeline [{:kind "trial" :source "north" :exit 5 :ms 23 :id 6}]}})]
      (is (= [{:id 6 :results [1 -1 -1 0]}] (:screen answer))))
    (is (= {:costs [] :selected :none :cost 4 :unused []}
           (trial "(probe:next group (data:vector))")))
    (let [choices "(data:vector :early :late :early)"
          rule "(network [branch label] (data:get branch label))"
          pool "(data:vector (data:record :early 0 :late 1) (data:record :early 1 :late 0))"
          pick (fn [prefer]
                 (:plan (ask (str "(define accepted ((probe:choose " rule " " prefer ") "
                                    pool " " choices "))"))))]
      (is (= {:costs [1 1] :selected :early :cost 1 :unused [:late]} (pick "probe:strongest")))
      (is (= {:costs [1 1] :selected :late :cost 1 :unused [:early]}
             (pick "(network [a n b m] (= a :late))"))))))

(deftest question-handoff
  ;; Keep the menu and the child situations across a wake. Reconstruct
  ;; them from source and inputs after a different plan displaces the cache.
  (let [source "(define a (strategy:fork strategy:prior
                   \"(define forecast (data:record :wind 0 :rain 1 :ice 0))\"))
              (define b (strategy:revise a \"forecast\" \"(data:record :wind 1 :rain 1 :ice 0)\"))
              (define c (strategy:revise a \"forecast\" \"(data:record :wind 0 :rain 0 :ice 1)\"))
              (define d (strategy:revise a \"forecast\" \"(data:record :wind 0 :rain 0)\"))
              (define probe-choice (probe:binary \"forecast\" 0 1 probe:strongest))
              (define first-choice (probe-choice (data:vector a b c d) (data:vector :ice :wind :rain)))
              (define accepted first-choice)
              (define wake-on (data:vector \"trial\"))
              (define on-wake (network [rows budget]
                (let-cell [remaining]
                  (define remaining (if (= (data:get (data:first rows) :exit) 1)
                                      (data:vector a b) (data:vector c d)))
                  (data:record :plan (probe-choice remaining (data:get first-choice :unused))))))"
        initial {:observations {} :plan source}
        resume (fn [n] (assoc initial :origin {} :observations
                         {:timeline [{:kind "trial" :id 1 :source "rain" :exit n :ms 25}]}))
        ask #(isolate/query! (:worker *context*) %)]
    (is (= {:selected :rain :cost 2 :costs [3 3 2] :unused [:ice :wind]} (:plan (ask initial))))
    (let [warm (ask (resume 1))]
      (is (:reused warm))
      (is (= {:selected :wind :cost 1 :costs [2 1] :unused [:ice]} (:plan warm)))
      (is (= [0] (:plan (ask {:plan "(define accepted (data:vector 0))"}))))
      (let [rebuilt (ask (resume 1))]
        (is (false? (:reused rebuilt)))
        (is (= (:plan warm) (:plan rebuilt)))))
    (is (= {:selected :none :cost 2 :costs [2 2] :unused [:ice :wind]} (:plan (ask (resume 0)))))))

(deftest screening-forecasts
  ;; The same rules compare station forecasts before the speed is known.
  ;; Predictions are networks, and only the disposable trial receives the wind.
  (let [source "(define still (strategy:fork strategy:prior
                   \"(define wind (strategy:instrument (network [speed] (< speed 10))))\"))
                (define gust (strategy:revise still \"wind\"
                   \"(strategy:instrument (network [speed] (< 9 speed)))\"))
                (define port (network [row] (data:get row :source)))
                (define screen (strategy:screen (strategy:predict port :exit)))
                (define accepted (data:vector (actions still) (actions gust)))
                (define wake-on (data:vector \"trial\"))
                (define on-wake (network [rows budget]
                   (let-cell [result pool]
                     (define result (screen (data:vector still gust) rows))
                     (define pool (data:get result :remaining))
                     (strategy:report
                       (if (= (data:count pool) 1)
                         (data:put (data:put strategy:yield :retain (data:first pool))
                           :basis (data:first (data:get result :basis)))
                         strategy:yield)
                       result))))"
        ask #(isolate/query! (:worker *context*) %)
        start {:observations {} :plan source}
        [calm strong] (:plan (ask start))
        report {:kind "trial" :source "wind" :ms 80 :id 3}
        run (fn [value] (ask (assoc start :origin {} :observations
                             {:timeline [(cond-> report value (assoc :exit value))]})))]
    (is (= [1 2] (mapv count [calm strong])))
    (doseq [[value actions scores] [[9 calm [1 -1]] [10 strong [-1 1]] [nil nil [0 0]]]]
      (let [reply (run value)]
        (is (= [] (:plan reply)))
        (is (= [{:id 3 :results scores}] (:screen reply)))
        (is (= actions (:retained reply)))
        (is (= (when value 3) (:basis reply)))))
    (let [packet {:timeline [(assoc report :exit 2) (assoc report :id 4 :exit 11)]}
          reply (ask (assoc start :origin {} :observations packet))]
      (is (= [{:id 3 :results [1 -1]} {:id 4 :results [-1]}] (:screen reply)))
      (is (not (contains? reply :retained)))
      (is (= (:screen reply) (:screen (#'graph/checked-plan reply :explore packet)))))))

(deftest hypothesis-report-boundary
  (let [s {:id 1 :results [1 -1 0]}
        t {:id 2 :results [0 1]}
        input {:timeline [{:id 1} {:id 2}]}
        answer {:plan [] :reused false :screen [s t]}
        checked #(#'graph/checked-plan % :explore input)]
    (is (= {:waves [] :screen [s t]} (checked answer)))
    (doseq [trace [[] {} [s s] [s (assoc t :id 3)] [(assoc s :note "untrusted")]
                   [(assoc s :results [])] [(assoc s :results (vec (repeat 13 0)))]
                   [(assoc s :results [true])] [(assoc s :results [2])]
                   [s (assoc t :results [-1])] [(assoc s :results [-1]) t]]]
      (is (thrown? Exception (checked (assoc answer :screen trace)))))
    (is (thrown? Exception (checked (dissoc answer :reused))))))

(deftest strategy-experiments
  ;; A station tests the same fresh wind speed on two dispatch policies.
  ;; The result includes a network. Supply its second input after choosing.
  (let [left "(strategy:instrument (network [wind]
                (data:record :cost wind :forecast (strategy:instrument (network [bias] (+ wind bias))))))"
        right "(strategy:instrument (network [wind]
                 (data:record :cost 5 :forecast (strategy:instrument (network [bias] (- wind bias))))))"
        pending "(strategy:instrument (network [wind] (let-cell [missing] (+ wind missing))))"
        program (fn [a b]
                  (str "(define station (strategy:fork strategy:prior "
                       (pr-str (str "(define sensor " a ")")) "))
                        (define second (strategy:revise station \"sensor\" " (pr-str b) "))
                        (define accepted 0)
                        (define wake-on (data:vector \"trial\"))
                        (define compare-wind
                          (event:compare (feed:matching (data:record :source \"station\")) :exit
                            (strategy:compare \"sensor\"
                              (network [b a] (< (data:get b :cost) (data:get a :cost))))))
                        (define on-wake
                          (network [events readings]
                            (define decision (compare-wind station second events))
                            (if (= decision :none) strategy:yield
                              (let-cell [result]
                                (define result (strategy:advance decision :forecast (data:get readings :bias)))
                                (strategy:adopt (strategy:continue (data:get result :value) wake-on) decision)))))"))
        source (program left right)
        initial {:observations {} :plan source}
        row {:id 1 :ms 20 :kind "trial" :source "station" :exit 4}
        query (fn [src event]
                {:plan src :origin {} :observations {:timeline [event] :bias 2}})
        ask #(isolate/query! (:worker *context*) %)]
    (is (:continuation (ask initial)))
    (let [hot (ask (query source row))
          cold (ask (query source row))]
      (is (:reused hot))
      (is (= cold (assoc hot :reused false)))
      (is (= [6 [1 1] [:load]] [(:plan hot) (:inputs hot) (mapv :op (:retained hot))])))
    (let [win (ask (query source (assoc row :exit 9)))]
      (is (= 7 (:plan win)))
      (is (= [:load :rewrite] (mapv :op (:retained win)))))
    (is (= 7 (:plan (ask (query source (assoc row :exit 5))))))
    (is (= 2 (:plan (ask (query (program pending right) row)))))
    (is (= 6 (:plan (ask (query (program left pending) row)))))
    (doseq [q [(query (program pending pending) row)
               (query source (dissoc row :exit))
               (query source (assoc row :source "another"))]]
      (is (= {:plan [] :reused false} (ask q))))))

(deftest budget-after-refutation
  ;; The same saved alternative must honor the budget at its own wake.
  (let [source (slurp (clojure.java.io/resource "observatory/fixtures/contrast.lain"))
        start {:trials-left 3}
        sample {:trials-left 2 :timeline [{:kind "trial" :source "solver/sample" :ms 100 :id 3 :exit 0}]}
        failure {:kind "refutation" :source "solver/adjust" :ms 150 :id 4}
        ask #(isolate/query! (:worker *context*) (assoc % :plan source))
        retry (fn [slots row] (ask {:origin [start sample] :observations {:trials-left slots :timeline [row]}}))]
    (is (:continuation (ask {:observations start})))
    (is (= "add" (get-in (ask {:origin start :observations sample}) [:plan :tool])))
    (let [hot (retry 1 failure)
          cold (retry 1 failure)]
      (is (:reused hot))
      (is (= cold (assoc hot :reused false)))
      (is (= "replace" (get-in hot [:plan :tool])))
      (is (= [:load :rewrite] (mapv :op (:retained hot)))))
    (is (= {:plan [] :reused false} (retry 0 failure)))
    (is (= {:plan [] :reused false} (retry 1 (assoc failure :source "solver/other"))))))

(deftest nested-weather-continuations
  ;; The second station is chosen at the first wake. Its observations
  ;; arrive later. Restoring the network must preserve both lexical scopes.
  (let [source "(define scale (data:get strategy:observations :scale))
                (define accepted (job \"wind\" (data:vector) (data:vector \"draft\") \"Measure wind\"))
                (define wake-on (data:vector \"trial\"))
                (define on-wake
                  (network [events readings]
                    (define wind (data:get readings :value))
                    (define forecast
                      (network [more latest]
                        (strategy:continue (+ (* scale wind) (data:get latest :value)) wake-on)))
                    (strategy:then (strategy:continue accepted wake-on) forecast)))"
        initial {:scale 3}
        first-reading {:value 7}
        query (fn [history observations]
                (cond-> {:plan source :observations observations}
                  history (assoc :origin history)))
        first-wake (query [initial] first-reading)
        next-wake (query [initial first-reading] {:value 4})
        ask #(isolate/query! (:worker *context*) %)]
    (is (:continuation (ask (query nil initial))))
    (let [step (ask first-wake)]
      (is (:reused step))
      (is (:continuation step))
      (is (not (contains? step :then))))
    (let [hot (ask next-wake)
          cold (ask next-wake)]
      (is (= {:plan 25 :wake ["trial"] :reused true} hot))
      (is (= (assoc hot :reused false) cold)))
    (is (:continuation (ask first-wake)))
    (is (= {:plan 28 :wake ["trial"] :reused false}
           (ask (assoc-in next-wake [:origin 1 :value] 8))))
    (is (:error (ask (update next-wake :origin conj {:value 10}))))
    (let [timed (update first-wake :plan str/replace
                  "(strategy:then (strategy:continue accepted wake-on) forecast)"
                  "(strategy:then-if-faster (strategy:continue accepted wake-on) forecast wind)")
          answer (ask timed)
          checked #'graph/checked-plan]
      (is (= 7 (:margin-ms answer)))
      (is (not (contains? answer :then)))
      (doseq [margin [0 7200000]]
        (is (= margin (:margin-ms (checked (assoc answer :margin-ms margin) :explore {})))))
      (doseq [margin [-1 7200001 3.2 true nil "1"]]
        (is (thrown? Exception (checked (assoc answer :margin-ms margin) :explore {}))))
      (is (:error (ask (update first-wake :plan str/replace
                       "(strategy:then (strategy:continue accepted wake-on) forecast)"
                       "(data:put (strategy:continue accepted wake-on) :margin-ms 0)")))))
    (let [with-count (update next-wake :plan str/replace "(+ (* scale wind) (data:get latest :value))"
                             "(+ (data:count events) (data:count more))")
          sample {:id 1 :ms 15 :source "station" :kind "trial"}]
      (is (= 3 (:plan (ask (-> with-count
                             (assoc-in [:origin 1 :timeline] [sample])
                             (assoc-in [:observations :timeline] [sample (assoc sample :id 2)])))))))
    (doseq [history [[] (vec (repeat 9 initial)) [initial nil] [initial {:value "source"}]]]
      (is (:error (ask (assoc next-wake :origin history)))))
    (doseq [invalid ["1" "\"(network [events budget] accepted)\"" "accepted"]]
      (let [bad (update first-wake :plan str/replace "wake-on) forecast)"
                        (str "wake-on) " invalid ")"))]
        (is (str/includes? (:error (ask bad)) "a network for strategy:then"))))))

(deftest wake-without-observations
  ;; A deadline can expire before either report. No observation can be
  ;; cited, but the incumbent situation still supplies the next job.
  (let [pool (isolate/pool 1 4)
        run (fn [text] (:result (graph/plan-effect pool text :explore [] {} {})))
        plan (tasks/resource "continue-work")
        forged (str/replace plan "choice)))" "(data:put choice :inputs (data:vector 1 2)))))")]
    (try
      (let [result (run plan)]
        (is (= "correct" (get-in result [:waves 0 0 :id])) (pr-str result))
        (is (nil? (get-in result [:waves 0 0 :tool])))
        (is (= [:load] (mapv :op (:retained result))))
        (is (not (contains? result :inputs))))
      (is (str/includes? (:error (run forged)) "trial-inputs"))
      (finally (isolate/shutdown! pool)))))

(deftest replay-observed-routes
  (let [pool (isolate/pool 1 8)
        run-plan (fn [text prior rows]
                   (:result (graph/plan-effect pool text :explore prior {:timeline rows})))
        path (tasks/resource "learn-route")
        prior [{:op :load :source "(define pick (network [x] \"west\"))"}]
        east {:source "implement/east" :id 3 :kind "finding" :ms 10}
        west {:source "implement/west" :id 5 :kind "finding" :ms 30}
        pair [east west]]
    (try
      (let [learn (run-plan path prior pair)
            retained (:retained learn)
            reverse-path (str/replace path "(network [x] \\\"east\\\")" "(network [x] \\\"west\\\")")
            reversed (run-plan reverse-path retained
                       [(assoc west :id 6 :ms 40) (assoc east :id 7 :ms 75)])
            margin (run-plan (str/replace path "metric 0)" "metric 20)") prior pair)
            tie (run-plan path prior [east (assoc west :ms 10)])
            missing (run-plan path prior [west])]
        (is (= [5 3] (:inputs learn)))
        (is (= [:load :rewrite] (mapv :op retained)))
        (is (= [7 6] (:inputs reversed)))
        (is (= [:load :rewrite :rewrite] (mapv :op (:retained reversed))))
        (is (= ["confirm-west"] (get-in reversed [:waves 1 0 :upon :roles])))
        (is (= prior (:retained margin) (:retained tie) (:retained missing)))
        (is (= [] (:inputs missing)))
        (is (= [5 3] (:inputs margin) (:inputs tie)))
        (is (not-any? #(str/includes? (:source %) "observations.lain") retained)))
      (let [bad (str/replace path "(data:get result :inputs)" "(data:vector 3 99)")]
        (is (re-find #"trial-inputs" (:error (run-plan bad prior pair)))))
      (is (:error (run-plan path prior [west east])))
      (is (:error (run-plan path prior [(assoc east :source "bad\") (define injected 0)") west])))
      (finally (isolate/shutdown! pool)))))

(deftest actor-rules
  (let [lib (w/library (:library *context*) "observatory/coordination.lain")
        src "(let-cell []
                (define a (actor:rule :a 1))
                (define b (actor:rule :b 2))
                (define c (actor:rule :a 3))
                (define rules (actor:combine a (actor:combine b c)))
                (data:vector (actor:choose a :a 0)
                             (actor:choose rules :b 0)
                             (actor:choose rules :a 0)
                             (actor:choose rules :unknown 4)))"]
    (is (= [1 2 3 4] (w/base (w/result (w/start (w/source lib "rules" src)) "rules"))))))

(deftest late-actor-bindings
  ;; The same open cell contributes to a compound rule before either
  ;; experiment supplies it. No table is copied out to the host.
  (let [lib (w/library (:library *context*) "observatory/coordination.lain")
        input (w/current (w/source lib "bindings"
                "(define late-step (actor:step receipt0 :request))
                 (define late-table (actor:rule :weather late-step))
                 (define late-answer (data:get (actor:choose late-table :weather :none) :effect))"))
        root {:world input :parent :none :action :initial}
        warm (w/child root (w/tell "receipt0" :forecast))
        cold (w/child root (w/tell "receipt0" :measure))
        observe #(w/observe (:world %) "late-answer")]
    (is (= [:pending :ready :ready :pending] (mapv (comp :status observe) [root warm cold root])))
    (is (= [:forecast :measure :forecast] (mapv (comp :value observe) [warm cold warm])))
    ;; Both choices are first assignments to the same port. Support
    ;; stamps alone cannot distinguish the two situation values.
    (is (= #{(w/cell-id input "receipt0")} (set (map :source (:evidence (observe warm))))))
    (is (= (:evidence (observe warm)) (:evidence (observe cold))))
    (is (sit/current? warm (observe warm)))
    (is (not (sit/current? cold (observe warm))))
    (is (= :incompatible (sit/join root warm cold [(observe warm)])))))

(deftest conditional-actor-handlers
  (let [lib (w/library (:library *context*) "observatory/coordination.lain")
        cursor (search/open-flow lib
           "(define revise (network [s]
              (data:record :done (data:put (data:get s :acc) :after (data:get s :context)))))
            (define unused (network [s] (data:record :done (* 2 (data:get s :item)))))
            (define first-handler (actor:rule :survey unused))
            (define override (actor:rule :survey revise))
            (define rules (actor:combine first-handler override))
            (define initial (actor:step :measure :wait))
            (define defaults (actor:combine (actor:rule :survey initial) (actor:rule :read initial)))
            (define ask-weather (actor:respond defaults rules (actor:step :unknown :wait)))
            (define respond (network [s]
              (data:record :done (ask-weather (data:get s :after) (data:get s :event)))))
            (flow:machine (data:record :next respond :reducers (actor:handlers rules)))")
        query (search/prepare-query cursor :next)
        ask (fn [kind after]
              (let [calls (volatile! 0)]
                (binding [search/*event* (fn [op _] (when (= op :fold) (vswap! calls inc)))]
                  [(query {:event {:kind kind} :after after}) @calls])))]
    (is (= [{:effect :measure :after :wait} 0] (ask :read :remember)))
    (is (= [{:effect :unknown :after :wait} 0] (ask :missing :request)))
    (is (= [{:effect :measure :after :request} 1] (ask :survey :request)))
    (is (= [{:effect :measure :after :remember} 1] (ask :survey :remember)))
    (is (= [{:effect :measure :after :request} 1] (ask :survey :request)))))

(deftest pairing-rules
  (let [lib (-> (:library *context*)
                (w/library "observatory/coordination.lain")
                (w/library "observatory/pairing.lain"))
        cursor (search/open-flow lib
          "(define allowed (actor:alongside (data:vector :announce) (data:vector :measure)))
           (define never (actor:alongside (data:vector) (data:vector)))
           (define table (actor:combine (actor:rule :alert never) (actor:rule :alert allowed)))
           (define announce (network [s input]
             (actor:step (data:get s :permission) :remember)))
           (define choose-pair (actor:pair-by announce table never))
           (flow:machine (data:record :next choose-pair))")
        query (search/prepare-query cursor :next)
        ask (fn [action permission step]
              (query {:event {:alongside {:kind action}} :permission permission
                      :transition {:effect :measure :after step :station 7}}))
        denied {:effect :incompatible :after :request}]
    ;; Same effect, distinct actions. The selected compound reads the
    ;; permission and the foreground continuation on each activation.
    (is (= {:effect :measure :after :testing :station 7 :background :announce}
           (ask :alert :announce :testing)))
    (is (= denied (ask :finish :announce :testing)))
    (is (= denied (ask :alert :busy :testing)))
    (is (= {:effect :measure :after :wait :station 7 :background :announce}
           (ask :alert :announce :wait)))))

(deftest independent-effects
  (let [lib (-> (:library *context*)
                (w/library "observatory/coordination.lain")
                controller/with-scheduling)
        src "(let-cell []
                (define pair (actor:alongside (data:vector :forecast) (data:vector :measure)))
                (define forecast (actor:step :forecast :wait))
                (define readout (actor:step :measure :testing))
                (define chosen (pair forecast readout))
                (define empty (data:vector))
                (define busy (data:record :inflight 2 :background 1))
                (define free (data:record :inflight 1 :background 1))
                (data:vector (data:get chosen :background) (data:get chosen :effect)
                  (data:get chosen :after) (data:get (pair readout forecast) :effect)
                  (data:get (actor:delivery forecast true) :after)
                  (data:get (actor:delivery forecast false) :after)
                  (schedule:idle busy empty empty) (schedule:idle free empty empty)
                  (schedule:idle free (data:vector 1) empty)))"]
    (is (= [:forecast :measure :testing :incompatible :remember :wait false true false]
           (w/base (w/result (w/start (w/source lib "paired" src)) "paired"))))
    (let [select (search/prepare-query
                   (search/open-flow lib
                     "(define ready (network [s]
                        (data:record :done (schedule:select-after (data:get s :offers)
                          :open (data:get s :checking) (data:get s :waiting) 3))))
                      (flow:machine (data:record :next ready :reducers schedule:reducers))") :next)
          offers [{:role "survey" :subject "map"} {:role "forecast" :subject "weather"}
                  {:role "calibrate" :subject "temperature"}]
          choose #(select {:offers offers :checking %1 :waiting %2})
          held (choose {"map" true} ["forecast"])]
      (is (= ["calibrate"] (mapv :role (:agents held))))
      (is (= ["survey" "forecast"] (mapv :role (:deferred held))))
      (is (= 3 (count (:agents (choose {} []))))))))

(deftest satisfied-requirements
  (let [lib (w/library (:library *context*) "observatory/exploration.lain")
        query (search/prepare-query
                (search/open-flow lib
                  "(define eligible-choice (network [s]
                      (data:record :done (eligible (data:get s :rows)
                        (data:get s :done) (data:get s :prefix)))))
                   (flow:machine (data:record :next eligible-choice))") :next)
        first-task {:id "survey" :needs {}}
        second-task {:id "publish" :needs {"map" true "report" true}}
        third-task {:id "review" :needs {"map" true}}
        items [first-task second-task third-task first-task]
        choose #(query {:rows items :done % :prefix [:start]})]
    (is (= [:start first-task first-task] (choose {})))
    (is (= [:start first-task third-task first-task] (choose {"map" true "report" false})))
    (is (= (into [:start] items) (choose {"map" true "report" true "unused" true})))))

(deftest conditional-resumption
  (let [raw (isolate/query! (:worker *context*)
              {:plan "(define alert (wake:either (wake:on \"finding\") (wake:on \"refutation\")))
                      (define narrowed (wake:both alert (wake:on \"finding\")))
                      (define wake-on (wake:project (wake:either narrowed narrowed)))
                      (define accepted (wake:project alert))"})
        lib (controller/with-scheduling (:library *context*))
        resume (search/prepare-query
                 (search/open-flow lib
                   "(define react (network [s]
                       (data:record :done (schedule:resume (data:get s :offers)
                         :open (data:record) (data:vector) 2 s))))
                    (flow:machine (data:record :next react
                      :reducers schedule:reducers))") :next)
        watch {:roles ["survey"] :since 1 :on (:wake raw)}
        offers [{:role "forecast" :watch watch} {:role "independent"}]
        old [{:source "survey" :id 1 :kind "finding"}
             {:source "independent" :id 2 :kind "finding"}
             {:source "survey" :id 3 :kind "proposal"}]
        fact {:source "trial" :parent "survey" :id 4 :kind "finding"}
        choose #(resume {:offers offers :facts %1 :done %2})
        held (choose old {})
        fired (choose (conj old fact) {})]
    (is (= ["finding" "refutation"] (:plan raw)))
    (is (= ["finding"] (:wake raw)))
    (is (= ["independent"] (mapv :role (:agents held))))
    (is (= :waiting (get-in held [:deferred 0 :signal :state])))
    (is (= {:state :evidence :facts [fact]} (get-in fired [:agents 0 :signal])))
    (is (= fired (choose (conj old fact) {})))
    ;; Reordering providers must not change which observation is newest.
    ;; Before any match, one report still leaves the other provider open.
    (let [latest {:source "station" :id 6 :kind "finding"}
          sources ["station" "survey"]
          pick (fn [roles facts done]
                 (let [decision (resume {:offers [(assoc-in (first offers) [:watch :roles] roles)]
                                         :facts facts :done done})]
                   (:signal (first (concat (:agents decision) (:deferred decision))))))]
      (is (= :waiting (:state (pick sources old {"station" true}))))
      (is (= :settled (:state (pick sources old {"station" true "survey" true}))))
      (doseq [roles [sources (vec (reverse sources))]]
        (is (= {:state :evidence :facts [fact]} (pick roles (conj old fact) {})))
        (is (= {:state :evidence :facts [latest]} (pick roles (conj old fact latest) {})))))
    ;; Freshness uses the ID, so gaps in the observation stream are harmless.
    ;; Selection should not activate a Lain reducer per unrelated event.
    (let [news {:source "survey" :id 12 :kind "finding"}
          unrelated (mapv #(assoc news :id % :source "other") (range 13 269))
          initial (conj old fact news)
          observe (fn [xs]
                    (let [events (volatile! [])]
                      (binding [search/*event* (fn [op id] (when (= op :fold) (vswap! events conj id)))]
                        [(choose xs {}) @events])))
          [found steps] (observe initial)]
      (is (= {:state :evidence :facts [news]} (get-in found [:agents 0 :signal])))
      (is (= 3 (count steps)))
      (is (= [found steps] (observe (into initial unrelated))))
      (is (= held (choose (into old unrelated) {}))))
    (is (= :settled (get-in (choose old {"survey" true}) [:agents 0 :signal :state])))))

(deftest bounded-delegation
  (let [lib (controller/with-scheduling (:library *context*))
        resume (search/prepare-query
                 (search/open-flow lib
                   "(define offer-choice (network [s]
                       (data:record :done (schedule:resume (data:get s :offers)
                         :open (data:record) (data:vector) (data:get s :slots) s))))
                    (flow:machine (data:record :next offer-choice
                      :reducers schedule:reducers))") :next)
        watch {:roles ["survey"] :since 4 :on ["finding"] :limit-ms 50 :target "survey" :since-ms 20}
        offers [{:role "forecast" :watch watch} {:role "independent"}]
        choose #(resume (merge {:offers offers :facts [] :now-ms 69 :retired [] :done {} :slots 2} %))
        full (choose {:now-ms 70 :slots 0})
        fact {:source "survey" :id 5 :kind "finding"}
        fresh (choose {:now-ms 70 :facts [fact]})
        settled (choose {:now-ms 71 :done {"survey" true}})
        after (choose {:now-ms 72 :retired ["survey"]})]
    (is (= 70 (:alarm-ms (choose {}))))
    (is (= ["independent"] (mapv :role (:agents (choose {})))))
    (is (= {:role "forecast" :target "survey" :until-ms 70} (:withdraw full)))
    (is (empty? (:agents full)))
    (is (= :expired (get-in after [:agents 0 :signal :state])))
    (is (= :settled (get-in settled [:agents 0 :signal :state])))
    (is (= {:state :evidence :facts [fact]} (get-in fresh [:agents 0 :signal])))
    (let [gated (assoc-in offers [0 :watch] (assoc watch :on ["trial"] :match {:exit 1}))
          select #(choose {:offers gated :now-ms %1 :facts [(assoc fact :kind "trial" :exit %2)]})]
      (is (= 70 (:alarm-ms (select 69 0))))
      (is (= (:withdraw full) (:withdraw (select 70 0))))
      (is (= :evidence (get-in (select 70 1) [:agents 0 :signal :state]))))
    (doseq [result [settled fresh after]]
      (is (not (contains? result :withdraw)))
      (is (= 0 (:alarm-ms result))))))

(deftest inherit-measurements
  ;; A survey can supply a forecast's subject. An explicit warning
  ;; wakes the forecast even while a new measurement is being checked.
  (let [lib (-> (:library *context*) controller/with-scheduling
                (w/library "observatory/feedback.lain") (w/library "observatory/settlement.lain")
                (w/library "observatory/conditional.lain") (w/library "observatory/before.lain"))
        dispatch (search/prepare-query
                   (search/open-flow lib
                     "(define readings (feed:matching (data:record :kind \"measurement\")))
                      (define inherit (schedule:prepare (schedule:inherit-results schedule:unchanged readings)))
                      (define enabled (network [board] (data:has? board :inbox)))
                      (define deliver (network [s] (data:record :done (data:get (data:get s :board) :offers))))
                      (define ready (schedule:before enabled inherit deliver))
                      (flow:machine (data:record :next ready :deliver deliver
                         :reducers (data:vector schedule:inherit inherit)))") :next)
        watch {:roles ["survey"] :since 5 :on ["warning"]}
        forecast {:id "forecast" :kind "continue" :subject "" :watch watch}
        other {:id "other" :kind "continue" :subject ""}
        sample {:id 6 :kind "measurement" :source "survey" :subject "east"}
        fresh (assoc sample :id 7 :subject "west")
        facts [sample fresh (assoc sample :id 8 :source "unrelated")]
        board {:inbox {:facts facts} :offers [other forecast] :alternatives ["east" "west"]
               :requirements [{:id "calibration"}] :done {"survey" true}}
        choose #(dispatch {:board (merge board %)})
        calls (atom [])]
    (is (= [other (assoc forecast :subject "west")] (choose {})))
    (is (= [other (assoc forecast :subject "east")] (choose {:alternatives ["east"]})))
    (let [continued (assoc forecast :watch (assoc watch :since 8 :carried ["survey"]))]
      (is (= [(assoc continued :subject "west")] (choose {:offers [continued]})))
      (is (= [continued] (choose {:offers [continued] :alternatives []})))
      (is (= [continued] (choose {:offers [continued]
                                  :inbox {:facts (conj facts (assoc fresh :id 9 :kind "warning"))}})))
      (is (= [""] (mapv :subject (choose {:offers [(assoc-in forecast [:watch :since] 8)]})))))
    (doseq [change [{:done {}} {:requirements []} {:alternatives []}
                    {:inbox {:facts [(assoc sample :id 5)]}}
                    {:inbox {:facts (conj facts (assoc fresh :id 9 :kind "warning"))}}
                    {:offers [other (assoc forecast :subject "north")]}]]
      (is (= (:offers (merge board change)) (choose change))))
    (binding [search/*event* (fn [action _] (swap! calls conj action))]
      (is (= [other forecast] (dispatch {:board (dissoc board :inbox)})))
      (is (empty? @calls))
      (is (= [other (assoc forecast :subject "west")] (choose {})))
      (is (= [:fold :fold] @calls)))))

(deftest repair-window
  ;; Two fleet proposals compete on range and payload. The charging
  ;; investigation has its own continuation and must still get a slot.
  (let [lib (-> (:library *context*) (w/library "observatory/exploration.lain")
                controller/with-scheduling (w/library "observatory/window.lain"))
        decide (search/prepare-query
                (search/open-flow lib
                  "(define fleet:hold (schedule:hold-for 40))
                   (define fleet:pause (schedule:window fleet:hold))
                   (define fleet:deliver (network [s] (data:record :done (data:get s :decision))))
                   (define fleet:dispatch (network [s]
                     (define board (data:get s :board))
                     (define allocation (data:record :winner (data:get board :winner)
                             :agents (data:take (data:get board :offers) 1)
                             :alarm-ms (data:get board :alarm-ms)))
                     (data:pick (data:get board :deliver)
                       (flow:next s :next fleet:deliver :decision allocation)
                       (data:record :done allocation))))
                   (define fleet:guard (network [s] (data:get (data:get s :board) :enabled)))
                   (define fleet:assign (schedule:assignment fleet:dispatch))
                   (define fleet:ready (schedule:screen fleet:assign fleet:guard fleet:pause))
                   (flow:machine (data:record :next fleet:ready :deliver fleet:deliver :reducers
                     (data:vector schedule:find-rival fleet:hold fleet:pause schedule:alarm fleet:assign)))") :next)
        repair {:kind "continue" :role "route" :id "fuel" :subject "van" :needs {}}
        independent (assoc repair :role "charging" :id "solar" :subject "charger")
        row (fn [id test kind] {:candidate id :test test :kind kind})
        rival [(row "bus" "range" "passed") (row "bus" "payload" "pending")]
        board {:alternatives ["van" "bus"] :requirements [{:id "range"} {:id "payload"}]
               :observations (into [(row "van" "range" "failed")] rival)
               :inbox {:facts [{:kind "refutation" :id 1 :subject "van"}
                               {:kind "refutation" :id 2 :subject "van"}]}
               :fact-ms [20 32] :offers [repair independent] :now-ms 38 :done {}
               :deliver false :enabled true :winner :none :alarm-ms 0}
        choose #(decide {:board (merge board %)})
        paused (choose {})]
    (is (= [independent] (:agents paused)))
    (is (= [{:id "fuel" :role "route" :fact 1 :rival "bus" :until-ms 60}] (:pauses paused)))
    (is (= 60 (:alarm-ms paused)))
    (is (= paused (choose {:now-ms 59}) (choose {:deliver true})))
    (is (= 46 (:alarm-ms (choose {:alarm-ms 46}))))
    (is (= 60 (:alarm-ms (choose {:alarm-ms 88}))))
    (doseq [change [{:now-ms 60} {:enabled false} {:winner "bike"} {:alternatives ["van"]}
                    {:observations [(row "van" "range" "failed") (first rival)]}
                    {:observations [(row "van" "range" "failed") (second rival) (second rival)]}
                    {:observations [(row "van" "range" "failed") (row "van" "payload" "pending")]}
                    {:requirements [{:id "range"} {:id "payload"} {:id "cost"}]}
                    {:observations [(row "van" "range" "failed") (row "bus" "range" "unknown") (second rival)]}
                    {:observations [(row "van" "range" "failed") (row "bus" "range" "failed") (second rival)]}]]
      (let [result (choose change)]
        (is (not (contains? result :pauses)))
        (is (= 0 (:alarm-ms result)))
        (when-not (:winner change) (is (= [repair] (:agents result))))))
    (let [watched (assoc repair :watch {:on ["finding"]})]
      (is (= [watched] (:agents (choose {:offers [watched]})))))))

(deftest bounded-prerequisite-wait
  (let [lib (controller/with-scheduling (:library *context*))
        resume (search/prepare-query
                 (search/open-flow lib
                   "(define window (schedule:grace 50))
                    (define bounded-choice (network [s]
                       (define h (data:record :grace (window (data:get s :needed) \"sensor\" s)))
                       (data:record :done (schedule:resume (data:get s :offers)
                         :open (data:get s :checking) (data:vector) 5 h))))
                    (flow:machine (data:record :next bounded-choice
                      :reducers schedule:reducers))") :next)
        offers [{:role "survey" :subject "map" :since-ms 30}
                {:role "forecast" :subject "weather" :since-ms 10}
                {:role "sensor" :subject "calibration" :since-ms 15}
                {:role "independent"}]
        choose #(resume (merge {:offers offers :now-ms 40 :calls ["sensor"] :checking {} :needed true} %))
        held (choose {})
        expired (choose {:now-ms 60})]
    (is (= ["sensor" "independent"] (mapv :role (:agents held))))
    (is (= [80 60] (mapv #(get-in % [:delay :until-ms]) (:deferred held))))
    (is (= 60 (:alarm-ms held) (:alarm-ms (choose {:now-ms 59 :offers (vec (reverse offers))}))))
    (is (= ["forecast" "sensor" "independent"] (mapv :role (:agents expired))))
    (is (= :expired (get-in expired [:agents 0 :delay :state])))
    (is (= 80 (:alarm-ms expired) (:alarm-ms (choose {:checking {"weather" true}}))))
    (let [unaffected {:offers (subvec offers 2)}]
      (is (= (choose unaffected) (choose (assoc unaffected :needed false)))))
    (let [checking {:checking {"weather" true "map" true}}]
      (is (= (choose checking) (choose (assoc checking :calls [])))))
    (doseq [board [{:now-ms 80} {:needed false} {:calls ["unrelated"]}]]
      (let [free (choose board)]
        (is (= 0 (:alarm-ms free)))
        (is (= (mapv :role offers) (mapv :role (:agents free))))))))

(deftest conditional-observations
  (let [lib (controller/with-scheduling (:library *context*))
        query (search/prepare-query
               (search/open-flow lib
                 "(define calibrate (schedule:preview \"calibration\"))
                  (define survey (schedule:preview \"survey\"))
                  (define plan (network [s]
                    (define board (data:get s :board))
                    (define slots (data:get s :slots))
                    (define first-plan (query:when true calibrate slots (data:get s :work) board))
                    (data:record :done (query:when true survey slots first-plan board))))
                  (flow:machine (data:record :next plan :reducers (data:vector calibrate survey)))")
               :next)
        calibration {:operation "calibration" :test "thermometer"}
        survey {:operation "survey" :test "range"}
        work {:tools [calibration]}
        board {:previews [] :active-tests [survey] :alternatives ["old" "new"]}
        choose #(query {:slots %1 :work %2 :board %3})
        calibration-choice (assoc work :preview {:candidate "new" :test "thermometer"})]
    (is (= work (choose 1 work board)))
    (is (= calibration-choice (choose 2 work board)))
    (is (= calibration-choice (choose 2 calibration-choice board)))
    (is (= work (choose 2 work (assoc board :previews ["other"]))))
    (is (= work (choose 2 work (assoc board :alternatives []))))
    (is (= {:tools [] :preview {:candidate "new" :test "range"}} (choose 1 {:tools []} board)))
    (is (= {:tools []} (choose 1 {:tools []} (assoc board :active-tests []))))))

(deftest competing-measurements
  (let [lib (-> (:library *context*) controller/with-scheduling
                (w/library "observatory/preview.lain"))
        query (search/prepare-query
               (search/open-flow lib
                 "(define oldest (network [xs] xs))
                  (define latest (network [xs] (data:reverse xs)))
                  (define thermometer (schedule:anticipate \"calibration\" oldest 2))
                  (define gauge (schedule:anticipate \"survey\" latest 3))
                  (define thermometer2 (schedule:batch \"calibration\" oldest 2))
                  (define gauge2 (schedule:batch \"survey\" latest 3))
                  (define plan (network [s]
                    (define board (data:get s :board))
                    (define slots (data:get s :slots))
                    (define measured (query:when true thermometer slots (data:get s :work) board))
                    (define fresh (query:when true thermometer2 slots (data:get s :work) board))
                    (data:record :done (data:vector
                      (query:when true gauge slots measured board)
                      (query:when true gauge2 slots fresh board)))))
                  (flow:machine (data:record :next plan :reducers
                     (data:vector thermometer gauge thermometer2 gauge2)))")
               :next)
        work {:tools [{:operation "calibration" :test "thermal"}]}
        board {:previews [] :provisional [] :alternatives ["a" "b" "c" "d"]
               :active-tests [{:operation "survey" :test "depth"}]}
        choose (fn [slots work board]
                 (let [[prior current] (query {:slots slots :work work :board board})]
                   (is (= prior current))
                   current))
        first-plan (choose 4 work board)
        prior (assoc board :previews ["depth"] :provisional ["c"])]
    (is (= {:test "thermal" :candidates ["a" "b"]} (:preview first-plan)))
    (is (= first-plan (choose 4 first-plan board)))
    (is (= work (choose 4 work (assoc board :alternatives []))))
    (is (= {:test "thermal" :candidate "d"} (:preview (choose 4 work (dissoc board :provisional)))))
    (is (= work (choose 4 work (dissoc prior :provisional))))
    (is (= work (choose 4 work (assoc prior :previews ["unrelated"]))))
    (is (= work (choose 1 work board)))
    (is (= {:test "depth" :candidates ["d" "c" "b"]} (:preview (choose 4 {:tools []} board))))
    (is (= {:test "depth" :candidates ["d" "b"]} (:preview (choose 4 work prior))))
    (is (= {:test "depth" :candidates ["d"]} (:preview (choose 2 work prior))))
    (is (= work (choose 4 work (assoc prior :provisional ["a" "b" "c"]))))))

(deftest bounded-scheduling-contract
  (let [raw (:plan (isolate/query! (:worker *context*) {:plan (tasks/resource "schedule")}))
        jobs (vec (flatten raw))
        probe (last jobs)
        ranks (:priority probe)]
    (is (= {:open 0 :verify 3 :repair 3} ranks))
    (is (= jobs (first (:waves (graph/validate raw :explore)))))
    (doseq [bad [(assoc ranks :open -1) (assoc ranks :repair 4)
                 (assoc ranks :repair true) (assoc ranks :effect :verify) (dissoc ranks :open)]]
      (is (thrown? Exception (graph/validate [(assoc probe :priority bad)] :explore))))
    (is (thrown? Exception (graph/validate [probe] true)))))

(deftest release-after-pruning
  (let [lib (-> (:library *context*)
                (w/library "observatory/exploration.lain")
                controller/with-scheduling
                (w/library "observatory/feedback.lain"))
        issue (search/prepare-query
               (search/open-flow lib
                 "(define want (feed:matching (data:record :test \"wheels\")))
                  (define feed-choice (feed:combine want (feed:limit 2 feed:all)))
                  (define release (schedule:release feed-choice))
                  (flow:machine (data:record :next release))") :next)
        row (fn [id c t k] {:candidate c :test t :experiment id :kind k})
        history [(row 1 "other" "wheels" "pending") (row 2 "fleet" "seats" "passed")
                 (row 3 "fleet" "vehicles" "pending") (row 4 "fleet" "wheels" "pending")
                 (row 5 "fleet" "axles" "pending") (row 6 "fleet" "cost" "failed")]
        decide (fn [pruned others demand]
                 (issue {:context demand :acc {:pruned pruned :checks []}
                         :item {:alternatives (into ["fleet"] others) :observations history}}))]
    (is (= {:pruned [] :checks []} (decide [] [] false)))
    ;; Filter before limiting, retain priority and release overlapping hits once.
    (is (= {:pruned ["fleet"] :checks [] :interrupt [4 3] :wake-release false}
           (decide ["fleet"] [] false)))
    (is (:wake-release (decide ["fleet"] ["other"] false)))
    (is (:wake-release (decide ["fleet"] [] true)))))

(deftest adaptive-check-order
  (let [project (fn [src n & [prior]]
                  (isolate/query! (:worker *context*) {:revision true :plan src :prior prior
                                                       :observations {:checks n}}))
        adaptive (project (tasks/resource "retry-order") 3)
        override (project
                   "(define challenger (strategy:revise strategy:prior \"rank-after\"
                      \"(order:promote (network [slot previous] (= slot 2)) 7
                                       (order:retry (order:lift rank)))\"))"
                   3 (:actions adaptive))
        fixed (project "(define challenger (strategy:fork strategy:root
                           \"(define rank-after (order:lift (network [slot] slot)))\"))" 3)]
    (is (= [[12 11 10] [0 11 10] [12 0 10] [12 11 0]] (get-in adaptive [:ranks :after])))
    (is (= [:load :rewrite] (mapv :op (:actions adaptive))))
    ;; Outer matching rules take precedence, including over a previous match.
    (is (= [[12 7 10] [0 7 10] [12 7 10] [12 7 0]] (get-in override [:ranks :after])))
    (is (= (vec (repeat 4 [1 2 3])) (get-in fixed [:ranks :after])))
    (is (:error (project "(define challenger (strategy:fork strategy:root
            \"(define rank-after (network [slot previous] (if (= previous 3) 256 slot)))\"))" 3)))
    (is (= (:ranks adaptive) (:ranks (project (tasks/resource "retry-order") 3))))
    (let [lib (w/library (:library *context*) "observatory/exploration.lain")
          query (search/prepare-query
                  (search/open-flow lib
                    "(define assess (network [s] (data:record :done (explore:search (data:get s :board) :none))))
                     (flow:machine (data:record :next assess :reducers explore:reducers))") :next)
          request {:alternatives ["drawing" "survey"] :tools 3 :prior-slot 3
                   :requirements (mapv #(hash-map :id %) ["length" "width" "area"])
                   :ranking (:ranks adaptive)
                   :observations [{:candidate "drawing" :test "width" :kind "pending" :prior-slot 1}]}
          schedule #(mapv :tests (:checks (query {:board %})))]
      ;; The drawing started after slot 1. A later unrelated failure at slot 3
      ;; alters the new survey, but cannot rewrite that earlier observation.
      (is (= [["length" "area"] ["area"]] (schedule request)))
      (is (= [["length" "area"] ["width"]] (schedule (assoc request :prior-slot 2))))
      (is (= [["length" "area"] ["length"]] (schedule (assoc request :ranking (:ranks fixed)))))
      (is (= [["length" "area" "angle"]]
             (schedule (-> request (assoc :prior-slot 4)
                           (update :requirements conj {:id "angle"}))))))))

(deftest fleet-search
  ;; Same witness network as SWE, one port, no patch, model or shell.
  (let [lib (-> (:library *context*)
                (w/library "observatory/exploration.lain")
                (w/library "observatory/learning.lain")
                controller/with-scheduling)
        plan "(define a (job \"first\" (data:vector) (data:vector \"bikes\") \"Take two bicycles\"))
              (define b (job \"second\" (data:vector) (data:vector \"trikes\") \"Take three tricycles\"))
              (define accepted (all-goals
                (schedule:by a (schedule:during :open 0 (schedule:fixed 2)))
                (schedule:by b (schedule:during :repair 0 (schedule:fixed 1)))))"
        proposals (:plan (isolate/query! (:worker *context*) {:plan plan}))
        scheduling (search/prepare-query
                    (search/open-flow lib
                      "(define order (network [s]
                         (define phase (schedule:phase (data:record) (data:get s :repair)))
                         (data:record :done (schedule:select (data:get s :offers)
                            phase (data:record) (data:get s :width)))))
                       (flow:machine (data:record :next order :reducers schedule:reducers))") :next)
        order (fn [repair width]
                (mapv :id (:agents (scheduling {:offers proposals :repair repair :width width}))))
        c (drain (search/open-flow lib
               "(define fits (= receipt0 true))
                (define fleet (goal (cell:reference fits)
                  (data:vector (explore:producer \"fleet\" (cell:reference receipt0)
                                                 (cell:reference fits)))))
                (flow:machine (data:record :knowledge (data:record) :value fleet
                  :situation (initial-situation (world:current)) :next (solve-unresolved :both)))"))
        query (search/prepare-query
               (search/open-flow lib
                 "(define assess (network [s] (data:record :done
                    (explore:search (data:get s :board) (data:get s :branch)))))
                  (flow:machine (data:record :next assess :reducers explore:reducers))") :next)
        candidates {"first" [2 5] "second" [4 3]}
        tests {"vehicles" "(= (+ bikes trikes) 7)" "wheels" "(= (+ (* 2 bikes) (* 3 trikes)) 17)"}
        board {:alternatives (order false 2) :requirements (mapv #(hash-map :id %) (keys tests))
               :tools 4 :observations []}
        branch #(-> % :machine :waiting vals first :state)
        decision (query {:board board :branch (branch c)})
        evidence (vec
                  (mapcat
                   (fn [{:keys [candidate] obligations :tests}]
                     (let [[b t] (candidates candidate)
                           src (str "(define bikes " b ")(define trikes " t ")")
                           {:keys [values]} (isolate/query! (:worker *context*)
                                              {:sources [src] :expressions (mapv tests obligations)})]
                       (mapv (fn [id ok] {:candidate candidate :test id
                                          :experiment (str candidate "/" id)
                                          :kind (if ok "passed" "failed")}) obligations values)))
                   (:checks decision)))
        failures (filter #(= "failed" (:kind %)) evidence)
        [ticket] (search/requests c)
        repaired (drain (search/resume c (assoc ticket :value (:experiment (first failures)))))
        [retry] (search/requests repaired)
        after (query {:board (assoc board :observations evidence) :branch (branch repaired)})]
    ;; Score the very same isolated check-order proposal on actual solver
    ;; observations, then try it on an unseen wrong answer with one slot.
    (let [source (tasks/resource "check-order")
          result (isolate/query! (:worker *context*) {:plan source :revision true
                                                     :observations {:checks 2}})
          compare-orders (search/prepare-query
                           (search/open-flow lib "(flow:machine (data:record :next lesson:compare
                             :reducers (data:vector lesson:score lesson:place)))") :next)
          event {:checks (vec (keys tests)) :current [] :proposal (:ranks result)
                 :slots 1 :planning-ms 499 :observations (mapv #(assoc % :ms 1000) evidence)}
          learned (compare-orders {:event event})
          future-board (assoc board :alternatives ["third"] :ranking (:ranking learned) :tools 1)
          decide #(query {:board % :branch (branch c)})
          [work] (:checks (decide future-board))
          third (isolate/query! (:worker *context*)
                  {:sources ["(define bikes 1)(define trikes 6)"]
                   :expressions (mapv tests (:tests work))})
          rejected (drain (search/resume c (assoc ticket :value "third/wheels")))
          active (assoc future-board :observations [{:candidate "third" :test "wheels"
                                                    :kind "failed" :experiment "third/wheels"}])
          revision (isolate/query! (:worker *context*) {:plan (tasks/resource "restore-order")
                      :observations {:checks 2} :prior (:actions result) :revision true})
          back (compare-orders {:event (assoc event :current (:ranking learned) :proposal (:ranks revision))})]
      (is (= [12 11] (:ranks result)))
      (let [conditional (isolate/query! (:worker *context*) {:plan (tasks/resource "retry-order")
                              :observations {:checks 2} :revision true})
            change (assoc event :proposal (:ranks conditional) :prior-slot 1)
            ruling (compare-orders {:event change})
            original (compare-orders {:event (assoc change :prior-slot 2)})
            older (compare-orders {:event (update change :observations
                     #(mapv (fn [row] (assoc row :prior-slot 1)) %))})
            moved (assoc future-board :ranking (:ranking ruling) :prior-slot 1)
            [vehicle] (:checks (decide moved))]
        ;; The latest failure changes the next order only. Crediting that
        ;; failure to earlier cases would bias the cost comparison.
        (is (:accepted ruling))
        (is (= (:timing learned) (:timing ruling) (:timing original)))
        (is (= [1 2] (:challenger ruling)))
        (is (= [2 1] (:challenger original)))
        (is (= :incumbent (:reason older)))
        (is (= ["vehicles"] (:tests vehicle)))
        (is (= ["wheels"] (get-in (decide (assoc moved :prior-slot 2)) [:checks 0 :tests])))
        (is (= [false] (:values (isolate/query! (:worker *context*)
                          {:sources ["(define bikes 1)(define trikes 5)"]
                           :expressions (mapv tests (:tests vehicle))})))))
      (is (= [true 4 3] ((juxt :accepted :before :after) learned)))
      (is (= {:before 4000 :after 3000 :planning 499 :slots 1} (:timing learned)))
      (is (= :cost (:reason (compare-orders {:event (assoc event :planning-ms 500)}))))
      (is (= :incumbent (:reason (compare-orders {:event (assoc event :slots 2)}))))
      (is (= [[1 2] [2 1]] ((juxt :incumbent :challenger) learned)))
      (is (= ["vehicles"] (get-in (decide (dissoc future-board :ranking)) [:checks 0 :tests])))
      (is (= ["wheels"] (:tests work)))
      (is (= [false] (:values third)))
      (is (= ["third"] (:pruned (query {:board active :branch (branch rejected)}))))
      (is (= [:load :rewrite] (mapv :op (:actions revision))))
      (is (= [false 3 4 [12 11]] ((juxt :accepted :before :after :ranking) back)))
      (is (= [[2 1] [1 2]] ((juxt :incumbent :challenger) back)))
      ;; A changed check set invalidates the ranking without removing a check.
      (let [changed (-> future-board (assoc :tools 3)
                        (update :requirements conj {:id "minimum"}))]
        (is (= ["vehicles" "wheels" "minimum"] (get-in (decide changed) [:checks 0 :tests]))))
      (is (= :stale (:reason (compare-orders {:event (update event :checks conj "minimum")}))))
      (is (= :incumbent (:reason (compare-orders {:event (assoc event :proposal [0 0])}))))
      (doseq [kind ["pending" "unknown"]]
        (let [incomplete (assoc-in (vec (take 2 evidence)) [0 :kind] kind)
              verdict (compare-orders {:event (assoc event :observations incomplete)})]
          (is (= [false :insufficient []] ((juxt :accepted :reason :cases) verdict)))))
      (doseq [bad ["true" "-1" "256"]]
        (is (:error (isolate/query! (:worker *context*)
                      {:revision true :observations {:checks 2}
                       :plan (str "(define challenger (strategy:fork strategy:root \"(define rank (network [slot] "
                                  bad "))\"))")})))))
    (is (= ["first" "second"] (:alternatives board)))
    (is (= [] (order false 0)))
    (doseq [offers [proposals (vec (reverse proposals))]]
      ;; Ties preserve the offered order. A ranking changes no other job.
      (let [tied (mapv #(assoc-in % [:priority :open] 1) offers)
            selected (:agents (scheduling {:offers tied :repair false :width 2}))]
        (is (= tied (mapv #(dissoc % :rank) selected)))))
    (let [all-passed (mapv #(assoc % :kind "passed") evidence)]
      (doseq [xs [["first" "second"] ["second" "first"]]]
        (let [calls (volatile! 0)
              decision (binding [search/*event* (fn [k _] (when (= k :fold) (vswap! calls inc)))]
                         (query {:board (assoc board :alternatives xs :observations all-passed)
                                 :branch (branch c)}))]
          (is (= 1 @calls))
          (is (= (first xs) (:winner decision)))
          (is (empty? (:checks decision)))))
      (let [decision (query {:board (assoc board :observations (vec (take-last 2 all-passed)))
                             :branch (branch c)})]
        (is (= "second" (:winner decision)))
        (is (empty? (:checks decision)))
        (is (= (:tools board) (:remaining decision)))))
    (is (= ["second"] (order (= :repair (get-in (branch repaired) [:request :kind])) 1)))
    (is (= :none (:winner decision)))
    (is (= 4 (count evidence)))
    (is (= ["first/wheels"] (mapv :experiment failures)))
    (is (= (:checkpoint ticket) (:checkpoint retry)))
    (is (not= (:ticket ticket) (:ticket retry)))
    (is (= ["first"] (:pruned after)))
    (is (= "second" (:winner after)))
    (is (= :completed (-> (search/resume repaired (assoc retry :value true)) drain :machine :status)))
    (is (= decision (query {:board board :branch (branch c)})))))

(deftest prioritizing-observations
  (let [lib (w/library (:library *context*) "observatory/feedback.lain")
        src "(define high (feed:highest :weight))
             (define once (feed:one-per :family))
             (define a (feed:then high once))
             (define b (feed:then once high))
             (define c (feed:then (feed:then feed:all high) once))
             (define d (feed:then feed:all (feed:then high once)))
             (define sample (network [s]
               (define xs (data:get s :rows))
               (data:record :done (data:vector (a xs) (b xs) (c xs) (d xs) (high xs)))))
             (flow:machine (data:record :next sample))"
        issue (search/prepare-query (search/open-flow lib src) :next)
        rows [{:id 1 :family :red :weight 1} {:id 2 :family :blue :weight 2}
              {:id 3 :family :red :weight 3} {:id 4 :family :gold :weight 2}]
        ids (fn [xs] (mapv #(mapv :id %) (issue {:rows xs})))]
    (is (= [[3 2 4] [2 4 1] [3 2 4] [3 2 4] [3 2 4 1]] (ids rows)))
    (is (= (vec (repeat 5 [])) (ids [])))))

(deftest feedback-composition
  (let [lib (w/library (:library *context*) "observatory/feedback.lain")
        src "(define r (feed:latest \"refuted\" 2))
             (define f (feed:latest \"finding\" 1))
             (define a (feed:matching (data:record :subject \"first\")))
             (define l (feed:combine r (feed:combine f a)))
             (define rr (feed:combine (feed:combine r f) a))
             (define none-first (feed:combine feed:none r))
             (define none-last (feed:combine r feed:none))
             (define same (feed:combine r r))
             (define rev (feed:combine f r))
             (define first-two (feed:limit 2 (feed:combine a r)))
             (define sample (network [s]
               (define xs (data:get s :facts))
               (data:record :done (data:vector (l xs) (rr xs) (none-first xs)
                 (none-last xs) (same xs) (rev xs) (first-two xs)))))
             (flow:machine (data:record :next sample))"
        query (search/prepare-query (search/open-flow lib src) :next)
        facts [{:id 4 :kind "finding" :subject "first"}
               {:id 3 :kind "refuted" :subject "second"}
               {:id 2 :kind "refuted" :subject "first"}
               {:id 1 :kind "refuted" :subject "third"}]
        ids (fn [xs] (mapv #(mapv :id %) (query {:facts xs})))]
    ;; Left bias, associativity, both identities, idempotence and noncommutativity.
    (is (= [[3 2 4] [3 2 4] [3 2] [3 2] [3 2] [4 3 2] [4 2]] (ids facts)))
    (is (= (vec (repeat 7 [])) (ids [])))))
