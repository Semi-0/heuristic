(ns tests.context-test
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is]]
            [lain-harness.catalog :as catalog]
            [lain-harness.context-store :as store]
            [observatory.context-io :as boundary]
            [observatory.controller :as controller]
            [observatory.solve-port :as port]
            [observatory.turn :as turn]
            [observatory.turn-trace :as observer]
            [observatory.view-trial :as view]
            [propagators.compiler-2.session.host :as host]
            [search.adapter :as search]
            [search.flow :as flow]
            [search.live :as live]
            [world.primitives :as world]))

(def library
  (delay (reduce world/library (live/install (controller/compiler))
                 ["search/receive.lain" "search/runner.lain" "observatory/strategies.lain"
                  "observatory/feedback.lain" "observatory/context.lain"
                  "observatory/flash/revision.lain"])))

;; Static, trusted fixture data only. No submitted policies or model text.
(defn- literal [x]
  (cond (map? x) (str "(data:record " (str/join " " (map literal (mapcat identity x))) ")")
        (vector? x) (str "(data:vector " (str/join " " (map literal x)) ")")
        :else (pr-str x)))

(defn- evaluate [src]
  (world/base (world/result (world/start (world/source @library "turn" src)) "turn")))

(defn- select-ids [frame]
  (evaluate (str "((context:project context:refutations) " (literal frame) ")")))

(defn- row [id tokens needs]
  {:id id :tokens tokens :needs needs :kind :tool :subject :x})

(def test-frame
  {:subject :x :pins [] :withdrawn [] :base 1 :reserve 1 :limit 9
   :rows [(row :cause 4 []) (assoc (row :fail 3 [:cause]) :kind :refutation)
          (row :noise 6 [])]})

(deftest preserve-support
  (is (= {:ids [:cause :fail] :status :ready :tokens 9} (select-ids test-frame)))
  (is (= {:ids [:noise] :status :ready :tokens 8}
         (select-ids (assoc test-frame :withdrawn [:cause]))))
  (is (= {:ids [] :status :overflow :required 9}
         (select-ids (assoc test-frame :pins [:fail] :limit 8))))
  (is (= {:ids [] :status :missing :missing [:cause]}
         (select-ids (assoc test-frame :pins [:fail] :withdrawn [:cause]))))
  (is (= :missing (:status (select-ids (-> test-frame (assoc :pins [:fail])
                                          (assoc-in [:rows 0 :needs] [:fail]))))))
  (is (= {:ids [:cause :fail :peer] :status :ready :tokens 10}
         (select-ids (-> test-frame (assoc :limit 10 :pins [:peer :cause])
                         (update :rows conj (row :peer 1 [:cause :fail]))))))
  (is (= {:ids [:cause :fail :noise] :status :ready :tokens 15}
         (select-ids (assoc test-frame :limit 15)))))

(defn- replay [first-frame second-frame final]
  (let [source (str "(define frames " (literal [first-frame second-frame]) ") (define required :fail)")
        owner (live/open! (-> @library (world/source "samples" source)
                              (world/library "examples/context-session.lain")))
        machine #(get (live/state owner 'stream) :machine)
        waiting #(-> (machine) :waiting vals first :state)
        submit #(let [[request] (flow/requests (machine))]
                  (live/submit! owner 'stream (assoc request :value %)))]
    (try
      (let [before (waiting)
            _ (submit 1)
            packet (:packet (waiting))]
        (is (= :suspended (:status (machine))))
        (submit final)
        (is (empty? (host/failures owner)))
        [(get-in before [:other :ids]) (get-in before [:packet :ids])
         (:ids packet) (:status (machine))])
      (finally (host/close! owner)))))

(deftest retain-the-source-not-a-measurement
  (let [peer (-> test-frame (assoc :limit 10 :pins [:peer])
                 (update :rows conj (row :peer 1 [])))]
    (is (= [[:noise] [:cause :fail] [:cause :fail :peer] :completed]
           (replay test-frame peer true)))
    (is (= [[:noise] [:cause :fail] [:noise :peer] :failed]
           (replay test-frame (assoc peer :withdrawn [:cause]) false)))))

(deftest tie-keeps-incumbent-on-a-fresh-cursor
  (let [all [:cause :fail :noise]]
    (is (= [all all [:noise] :completed]
           (replay (assoc test-frame :limit 15) test-frame true)))))

;; One fixture token per UTF-8 byte in a role-framed transcript. Count
;; request delimiters once, and use the exact same framing on readback.
(defn- bytes-used [messages]
  (alength (.getBytes (apply str (for [{:keys [role content]} messages]
                                   (str "<" (name role) ">\n" content "\n"))) "UTF-8")))

(defn- db []
  (store/install!
    (catalog/open! (str (java.nio.file.Files/createTempDirectory
                          "selection" (make-array java.nio.file.attribute.FileAttribute 0))))))

(deftest independent-role-and-budget-boundary
  (let [db (db)
        add (fn [id readers kind text needs]
              (boundary/archive! db bytes-used
                {:id id :readers readers :kind kind :subject :x
                 :role :user :text text :needs needs}))
        big (str (apply str (repeat 109000 "x")) "😀")
        log [(add :goal #{:author :solver} :goal "Solve" [])
             (add :reply #{:solver} :format "Submit ready" [])
             (add :prior #{:author} :tool "first test" [])
             (add :refuted #{:author} :refutation "failed" [:prior])
             (add :bulk #{:author} :tool big [])
             (add :green #{:author} :public "public pass only" [])]
        frame (boundary/frame log :author
                {:subject :x :base 2 :reserve 12 :limit 90
                 :pins [:goal :green] :withdrawn []})
        selected (select-ids frame)
        read-packet #(boundary/request! db (fn [ms] (+ 2 (bytes-used ms))) frame %)
        prompt (read-packet selected)]
    (is (= [:goal :prior :refuted :green] (:ids selected)))
    (is (= ["Solve" "first test" "failed" "public pass only"]
           (mapv :content (:messages prompt))))
    (is (= (:tokens selected) (+ 12 (:tokens prompt))))
    (is (not-any? #(= :bulk (get-in % [:result :id])) @(:journal db)))
    (is (= "x😀" (:text (store/read! db :bulk 108999 2))))
    (doseq [ids [[:goal :reply :green] [:goal :refuted :green] [:goal] [:green :goal]]]
      (is (thrown? Exception (read-packet {:status :ready :ids ids}))))
    (is (thrown? Exception (boundary/request! db (constantly 79) frame selected)))
    (is (thrown? Exception (boundary/frame (conj log (first log)) :author frame)))))

(deftest allocation-author-receives-post-order-feedback
  (doseq [[outcome prompt] [[:length #"budget ran out"] [:invalid #"failed validation"]
                            [:initial #"Review"] [:accepted #"is active"]]]
    (let [board {:rejected 0 :revisions 0 :remaining 99 :green 1 :roster {:done ["integrate"]}}
          receipt {:outcome outcome :active (if (= outcome :accepted) "v1" "v0")
                   :error "Missing definition of accepted"
                   :rejected (if (#{:length :invalid} outcome) 1 0)
                   :revisions (if (= outcome :accepted) 1 0) :remaining 12}
          result (evaluate (str "(revision:brief " (literal board) " " (literal receipt) ")"))]
      (is (re-find #"replaces the active policy" (:instruction result)))
      (is (not (str/includes? (:instruction result) "Include architect")))
      (when (= outcome :accepted)
        (is (str/includes? (:diagnostic result) "may keep its strategy"))
        (is (str/includes? (:diagnostic result) "restarts its opening rule")))
      (is (= (:active receipt) (:active result)))
      (is (= (if (= outcome :invalid) (:error receipt) :none) (:validation-error result)))
      (is (= (merge board (select-keys receipt [:rejected :revisions :remaining])) (:board result)))
      (is (re-find prompt (:diagnostic result))))))

(def selectors (delay (turn/prepare (controller/compiler))))

(deftest separate-review-is-a-scoped-one-use-grant
  (let [source [2 "reader"] peer [4 "peer"] stranger [4 "other"] late [8 "peer"]
        invitation {:reader "reader" :reviewer "peer" :subject "x" :version 0}
        payload (promise)
        promises (atom {source payload peer (promise) stranger (promise) late (promise)})
        active {:pending promises :preparing (atom {}) :outputs (atom {peer 7 source 12})
                :turns {:delegate (fn [item id]
                                    (is (= (assoc invitation :output 7) item))
                                    (is (= "proposal" id))
                                    {:context {:author true} :challenge {:targets [:miss]}
                                     :messages [{:role :system :content "rank"}]})}
                :rt {:board (atom {:draining []})}}
        start (fn [lease id] (port/start! active lease {:id id :review source}))]
    (deliver payload {:id "solver" :invitation invitation :claimed (atom false)
                      :messages [{:role :user :content "private"}] :deadline 777})
    (is (thrown? Exception (start stranger "wrong-worker")))
    (is (thrown? Exception (start peer "solver")))
    (swap! (get-in active [:rt :board]) assoc :draining [source])
    (is (thrown? Exception (start peer "withdrawn")))
    (swap! (get-in active [:rt :board]) assoc :draining [])
    (is (= "proposal" (:started (start peer "proposal"))))
    (is (= [{:role :system :content "rank"}] (:messages @(get @promises peer))))
    (is (= 777 (:deadline @(get @promises peer))))
    (is (thrown? Exception (start late "second")))
    (swap! promises dissoc source)
    (is (thrown? Exception (start late "expired")))
    (is (not (realized? (get @promises late))))))

(deftest concurrent-revision-current-owner-only
  (let [ctx {:roles #{"reader" "peer"} :policies (atom {})}
        invite {:reader "reader" :reviewer "peer" :subject "x" :version 0
                :challenge {:targets [:miss]}}
        grant (assoc invite :id "review" :delegated true)
        reply {:finish-reason "stop" :text "a proposed rule"}]
    (turn/delegate! ctx invite "review")
    (is (thrown? Exception (turn/delegate! ctx invite "other")))
    (is (= :stale (turn/offer! ctx "peer" grant reply)))
    (is (= :stale (turn/offer! ctx "reader" (assoc grant :id "other") reply)))
    (turn/retire! ctx "reader" grant)
    (is (= :stale (turn/offer! ctx "reader" grant reply)))
    (turn/delegate! ctx invite "fresh")
    (turn/retire! ctx "reader" grant)
    (is (= :proposed (turn/offer! ctx "reader" (assoc grant :id "fresh") reply)))
    (is (= "a proposed rule" (get-in @(:policies ctx) [["reader" "x"] :offer :source])))
    (is (not (contains? @(:policies ctx) ["peer" "x"])))))

(deftest concurrent-review-expires-on-withdrawal
  (let [ctx {:roles #{"reader" "peer"} :select @selectors :policies (atom {}) :db (db)
             :withdrawn (atom #{}) :measure bytes-used :journal (atom []) :reserve 12}
        input {:subject "x" :before [{:role "user" :content "private objective"}]
               :updates [{:role "user" :content "private counter"}] :after [] :pins []
               :limit 1250 :protocol "Respond with the exact answer" :remaining 3
               :feedback "observed" :reviewer "peer"}
        add (fn [id exit]
              (turn/remember! ctx {:id id :kind "shell" :subject "x" :role "user" :exit exit
                                   :text (str "private " (apply str (repeat 690 "x")))
                                   :readers ["reader"] :needs []}))
        solve #(turn/compose! ctx "reader" %)]
    (add "first" 3) (add "noise" 0)
    (is (thrown? Exception (solve (assoc input :reviewer "reader"))))
    (is (= :limited (get-in (solve (assoc input :remaining 1)) [:context :review])))
    (let [packet (solve input)
          offer (:invitation packet)
          review (turn/delegate! ctx (assoc offer :output 7) "test")]
      (is (= 7 (get-in review [:context :reserve])))
      (is (= 12 (get-in review [:challenge :contract :reserve])))
      (is (= [:first] (get-in packet [:context :ids])))
      (is (= :selected (get-in packet [:context :rescue])))
      (is (false? (get-in packet [:context :author])))
      (is (not (str/includes? (pr-str (:messages review)) "private")))
      (is (= [] (get-in review [:context :ids])))
      (is (= :reviewing (get-in (solve input) [:context :review])))
      (turn/retract! ctx ["first"])
      (add "second" 9) (add "later" 0)
      (is (= :proposed (turn/offer! ctx "reader" (assoc offer :id "test" :delegated true)
                                   {:finish-reason "stop" :text "a candidate"})))
      (let [after (:context (solve input))]
        (is (= :expired (:review after)))
        (is (= [:second] (:ids after)))
        (is (= 0 (:version after)))
        (is (empty? (:trials after)))))))

(deftest recover-only-supported-observations
  (let [deliver (:deliver @selectors)
        input {:packet {:status :ready :author false :ids [:noise]}
               :required [:fail] :frame test-frame}]
    (is (= [:cause :fail] (:ids (deliver input))))
    (is (= :missing (:status (deliver (assoc-in input [:frame :withdrawn] [:cause])))))
    (is (= :missing (:status (deliver (assoc input :required [:foreign])))))
    (is (= :overflow (:status (deliver (assoc-in input [:frame :pins] [:noise])))))
    (doseq [packet [{:author true} {:ids [:cause :fail]} {:status :overflow}]]
      (is (= {:status :unchanged} (deliver (update input :packet merge packet)))))))

(deftest rescue-preserves-the-measured-packet-on-overflow
  (let [ctx {:select @selectors :roles #{"one"} :db (db)
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})
             :measure (fn [ms]
                        (if (and (< 1 (count ms)) (= "unaffordable" (:content (peek ms))))
                          500 (bytes-used ms)))}
        input {:subject "x" :before [{:role "user" :content "goal"}] :after []
               :limit 70 :pins [] :remaining 0 :feedback "observed"}
        note (fn [id body exit]
               (turn/remember! ctx {:id id :kind "shell" :subject "x" :text body
                                    :role "user" :needs [] :readers ["one"] :exit exit}))]
    (note "error" "unaffordable" 7)
    (note "noise" "a sufficiently long line of noise" 0)
    (let [result (turn/compose! ctx "one" input)]
      (is (= :overflow (get-in result [:context :rescue])))
      (is (= [:noise] (get-in result [:context :ids])))
      (is (= "a sufficiently long line of noise" (:content (peek (:messages result)))))
      (is (= 0 (get-in result [:context :version]))))))

(defn- anonymous-rows [plan]
  (let [sample (last (edn/read-string (second (str/split-lines plan))))]
    (:rows (first (filter map? (tree-seq coll? seq (edn/read-string sample)))))))

(deftest pack-priority-runs
  (let [rows [(row :source 2 []) (row :a 3 [:source]) (row :b 1 [:source])
              (row :large 10 []) (row :small 1 []) (row :zero 0 [])
              (row :step 3 [:a]) (row :start 4 [])]
        frame {:rows rows :subject :x :pins [] :withdrawn [] :base 1 :reserve 1
               :complete false :estimate 24 :priority [:start :large :a :step :small :b :zero]}
        check (fn [options ids total]
                (let [packet ((:rank @selectors) (merge frame options))]
                  (is (= {:path :ranked :status :ready :ids ids :tokens total} packet))))]
    (check {:limit 2} [:zero] 2)
    (check {:limit 10} [:source :b :small :zero :start] 10)
    (check {:limit 12} [:source :a :small :zero :start] 12)
    (check {:limit 13} [:source :a :b :small :zero :start] 13)
    ;; The step shares the already paid source and A. It fits at 14.
    (check {:limit 14} [:source :a :zero :step :start] 14)
    (check {:limit 14 :pins [:step]} [:source :a :zero :step :start] 14)
    (check {:limit 14 :withdrawn [:source]} [:small :zero :start] 7)
    (check {:limit 14 :priority [:missing :large :large :start :b :zero :small]}
           [:large :small :zero] 13)
    (check {:limit 25 :pins [:a]} [:source :a :large :small :zero :step :start] 25)))

(deftest targets-come-from-visible-terminal-evidence
  (let [choose (:observe @selectors)
        observation (fn [id exit] (assoc (row id 5 []) :reported true :exit exit))
        frame {:subject :x :withdrawn []
               :rows [(observation :failed 7)
                      (assoc (observation :foreign 9) :subject :y)
                      (observation :passed 0)
                      (assoc (row :spoof 5 []) :exit 8)]}
        failed (update frame :rows conj (observation :later -9))
        rejection (update failed :rows conj (assoc (row :bad 5 []) :kind :refutation)
                                            (observation :last 3))]
    (is (= [] (choose (assoc frame :rows []))))
    (is (= [:failed] (choose frame)))
    (is (= [:later] (choose failed)))
    (is (= [:bad] (choose rejection)))
    (is (= [:last] (choose (assoc rejection :withdrawn [:bad]))))
    (is (= [] (choose (assoc failed :withdrawn [:failed :later]))))))

(deftest trusted-outcomes-and-changing-budgets
  (let [ctx {:select @selectors :roles #{"one" "two"} :db (db) :measure bytes-used
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})
             :query (fn [{:keys [plan]}]
                      (let [n (count (anonymous-rows plan))
                            ids (vec (range n))]
                        (is (some #(= [true 7] (take-last 2 %)) (anonymous-rows plan)))
                        (is (not (re-find #"secret|noise|stage-[ab]" plan)))
                        {:plan {:incumbent [ids] :candidate [(assoc ids 0 1 1 0)]}}))}
        input {:subject "x" :before [{:role "user" :content "Answer unknown."}]
               :after [{:role "user" :content "Only one word."}]
               :protocol "Return a tool action." :feedback "observed" :pins []
               :remaining 3 :limit 1200}
        key ["one" "x"]
        prompt (fn [s & [override]]
                 (turn/compose! ctx "one"
                   (merge (assoc input :updates [{:role "user" :content s}]) override)))
        add (fn [id who code]
              (turn/remember! ctx {:id id :kind "shell" :role "user" :text (apply str (repeat 620 "x"))
                                   :subject "x" :needs [] :readers [who] :exit code}))]
    (doseq [x [true 256 "7" 1.0]] (is (thrown? Exception (add "invalid" "one" x))))
    (add "secret" "two" 7)
    (add "noise" "one" nil)
    (is (= [] (get-in (prompt "first") [:context :observed])))
    (add "stage-a" "one" 7)
    (add "output-a" "one" 0)
    (let [blocked (prompt "balance one" {:limit 900})]
      (is (= :overflow (get-in blocked [:context :author-blocked])))
      (is (false? (get-in blocked [:context :author])))
      (is (nil? (:challenge blocked)))
      (is (= :selected (get-in blocked [:context :rescue])))
      (is (= [:stage-a] (get-in blocked [:context :ids])))
      (is (= 0 (get-in blocked [:context :version]))))
    (let [offer (prompt "balance one")
          grant {:id "revision" :subject "x" :version 0 :challenge (:challenge offer)}
          answer {:finish-reason "stop" :text "a candidate"}]
      (is (get-in offer [:context :author]))
      (is (= [:stage-a] (get-in offer [:context :observed])))
      (let [ms (:messages offer)]
        (is (not (re-find #"Return a tool action|Answer unknown|Only one word" (pr-str ms))))
        (is (str/includes? (:content (first ms)) "(define prioritize ...)"))
        (is (str/includes? (:content (first ms)) "by name without parentheses"))
        (is (str/includes? (:content (first ms)) "Generalize across token sizes and exit codes"))
        (is (= {:role :user :content "Write the Lain ranking rule for the missed evidence in the final record."} (second ms)))
        (is (= "balance one" (:content (nth ms 2))))
        (is (str/includes? (:content (last ms)) "\"exit\":7")))
      (is (= :proposed (turn/offer! ctx "one" grant answer)))
      (is (= :defer (get-in (prompt "new" {:protocol "new protocol"}) [:context :review])))
      (add "stage-b" "one" 8)
      (add "output-b" "one" 0)
      (let [now (prompt "longer new budget" {:remaining 1})
            trials (get-in now [:context :trials])]
        (is (= [:validate :retain] (mapv :status trials)))
        (is (= [[:stage-a] [:stage-b]] (mapv :targets trials)))
        (is (= [:stage-b] (get-in now [:context :ids])))
        (is (= ["Return a tool action." "Answer unknown." "longer new budget"]
               (mapv :content (take 3 (:messages now)))))
        (is (= "Only one word." (:content (last (:messages now)))))
        (is (= 6 (- (get-in trials [1 :candidate :tokens]) (get-in trials [0 :candidate :tokens]))))
        (is (nil? (:offer (get @(:policies ctx) key))))))))

(deftest feedback-continuations
  (let [sample {:frame (assoc test-frame :required [:fail] :seen [])
                :packet {:status :ready :ids [:noise]} :previous false :remaining 1}
        monitor (:monitor @selectors)
        review (:review @selectors)
        offer {:pending true :compatible true :intact true :trained false :reviewing false}
        compare-packets (fn [a b]
                          ((:recover @selectors) {:incumbent {:status :ready :ids a}
                                                  :candidate {:status :ready :ids b}
                                                  :remaining 0 :required [:peer :fail] :seen [:peer]}))]
    (is (= :observe (review (assoc offer :pending false))))
    (is (= :reviewing (review (assoc offer :pending false :reviewing true))))
    (is (= :train (review offer)))
    (is (= :test (review (assoc offer :trained true))))
    (is (= :expired (review (assoc offer :intact false))))
    (is (= :defer (review (assoc offer :compatible false))))
    (is (= :revise (monitor sample)))
    (is (= :inspect (monitor (assoc sample :remaining 0 :previous true))))
    (is (= :limited (monitor (assoc sample :remaining 0))))
    (is (= :covered (monitor (assoc-in sample [:packet :ids] [:cause :fail]))))
    (is (= :covered (monitor (assoc-in sample [:frame :required] []))))
    (is (= :missing (monitor (assoc-in sample [:frame :required] [:private]))))
    (is (= :stale (monitor (assoc-in sample [:frame :seen] [:fail]))))
    (is (= :blocked (monitor (assoc-in sample [:packet :status] :overflow))))
    (is (= :unreachable (monitor (assoc-in sample [:frame :limit] 8))))
    (is (= :unreachable (monitor (assoc-in sample [:frame :withdrawn] [:cause]))))
    (is (= :restore (compare-packets [:peer] [:peer :fail])))
    (is (= :revise ((:recover @selectors) {:incumbent {:status :ready :ids [:peer]}
                                           :candidate {:status :ready :ids [:peer]}
                                           :remaining 1 :required [:peer :fail] :seen [:peer]})))
    (is (= :keep (compare-packets [:peer] [:fail])))
    (is (= :keep (compare-packets [:peer :fail] [:peer :fail])))))

(deftest autonomous-view-and-recovery
  (let [checks (atom [])
        ctx {:select @selectors :roles #{"one" "two"} :db (db) :measure bytes-used
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})
             ;; Controlled orders for tests of the trusted port. The separate
             ;; solve fixture runs the actual source in isolated Situations.
             :query (fn [{:keys [plan]}]
                      (let [n (count (anonymous-rows plan))
                            ids (vec (range n))
                            default (if (= n 7) [1 0 2 3 4 5 6] ids)
                            custom (vec (concat [0] (reverse (rest ids))))
                            promoting? (str/includes? plan "view:proposal \"better\"")]
                        (swap! checks conj n)
                        {:plan (if promoting? {:incumbent [ids] :candidate [(assoc ids 0 1 1 0)]}
                                   {:incumbent [custom] :candidate [default]})}))}
        input {:subject "x" :before [{:role "user" :content "goal"}] :after []
               :pins ["peer"] :remaining 3 :limit 900}
        compose (fn [keys & [options]]
                  (turn/compose! ctx "one" (merge input {:feedback keys} options)))
        add (fn [id kind size]
              (turn/remember! ctx {:id id :kind kind :text (apply str (repeat size id)) :role "user"
                                   :subject "x" :needs [] :readers ["one"]}))
        submit (fn [packet]
                 (turn/offer! ctx "one" {:id "revision" :subject "x" :version 0
                                         :challenge (:challenge packet)}
                              {:finish-reason "stop" :text "better"}))
        key ["one" "x"]]
    (add "peer" "public" 1)
    (is (= :covered (get-in (compose ["peer"]) [:context :review])))
    (add "a" "constraint" 480)
    (add "b" "tool" 480)
    (is (= :missing (get-in (compose ["private"]) [:context :review])))
    (is (= :limited (get-in (compose ["a"] {:remaining 0}) [:context :review])))
    (let [prompt (compose ["a"])]
      (is (true? (get-in prompt [:context :author])))
      (is (= :revise (get-in prompt [:context :review])))
      (is (str/includes? (:content (last (:messages prompt))) "\"kind\":\"constraint\""))
      (is (= :proposed (submit prompt)))
      (is (= :stale (:status (turn/trial! ctx (assoc input :id "revision" :required ["a"]
                                                     :reader "one")))))
      (is (= :defer (get-in (compose ["a"] {:limit 920}) [:context :review])))
      (let [changed (compose ["a"] {:output 8})]
        (is (= :defer (get-in changed [:context :review])))
        (is (= 8 (get-in changed [:context :reserve])))
        (is (empty? @checks)))
      (is (= :stale (get-in (compose ["a"]) [:context :review])))
      (is (= [3] @checks))
      (add "c" "constraint" 480)
      (add "d" "tool" 480)
      (let [second (compose ["c"])]
        (is (= [:peer :c] (get-in second [:context :ids])))
        (is (= :retain (get-in second [:context :review])))
        (is (= 1 (get-in second [:context :version])))
        (is (= "better" (:source (get @(:policies ctx) key)))))
      (is (= :stale (submit prompt)))
      (add "e" "refutation" 480)
      (add "f" "constraint" 480)
      (let [restored (compose ["e"] {:remaining 0})]
        (is (= [:peer :e] (get-in restored [:context :ids])))
        (is (= :restore (get-in restored [:context :review])))
        (is (= 0 (get-in restored [:context :trials 0 :ancestor])))
        (is (= 2 (get-in restored [:context :version])))
        (is (= view/initial (:source (get @(:policies ctx) key)))))
      (is (= :covered (get-in (compose ["e"]) [:context :review])))
      (is (= [3 5 7] @checks))
      (is (= 0 (get-in (turn/compose! ctx "two" (assoc input :pins [] :feedback ["e"]))
                       [:context :version])))
      (is (= 7 (count @(:journal ctx))))
      (is (= :stale (submit prompt))))))

(deftest measured-branch-needs-a-current-grant
  (let [exec (java.util.concurrent.Executors/newSingleThreadExecutor)
        ctx {:select @selectors :roles #{"one" "two"} :db (db) :measure bytes-used
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})}
        lease [1 "one"]
        envelope {:subject "x" :before [{:role "user" :content "goal"}] :after []
                  :pins [] :feedback [] :limit 900}
        board (atom {:remaining 4 :draining []})
        scope (fn [] {:pending (atom {lease (promise)}) :rt {:board board}
                      :preparing (atom {}) :executor exec :outputs (atom {lease 7})
                      :turns {:snapshot (partial turn/snapshot ctx)
                              :publish (fn [_ _ commit] (commit))}})
        launch (fn [s end]
                 (let [op {:id "key" :prepare true :deadline end :turn envelope}]
                   (is (thrown? Exception (port/start! s lease (assoc-in op [:turn :output] 12))))
                   (is (= {:preparing "key"} (port/start! s lease op)))
                   (is (thrown? Exception (port/start! s lease op)))
                   (.get ^java.util.concurrent.Future (get-in @(:preparing s) [lease :job]))
                   (is (thrown? Exception (port/start! s lease {:id "other" :collect true})))))
        take! (fn [s] (port/start! s lease {:id "key" :collect true}))
        add (fn [id reader]
              (turn/remember! ctx {:id id :kind "constraint" :role "user" :text "entry"
                                   :subject "x" :readers [reader] :needs []}))]
    (try
      (add "base" "one")
      (doseq [mutation [:expired :arrived :changed :withdraw :balance :unrelated]]
        (let [s (scope)
              p (get @(:pending s) lease)]
          (launch s (if (= mutation :expired) 0 Long/MAX_VALUE))
          (case mutation
            :expired nil
            :arrived (add "new" "one")
            :withdraw (turn/retract! ctx ["base"])
            :balance (swap! board update :remaining dec)
            :changed (swap! (:policies ctx) assoc ["one" "x"]
                            {:version 1 :source view/initial :last :restore})
            :unrelated (add "private" "two"))
          (let [result (take! s)]
            (is (empty? @(:preparing s)))
            (if (= :unrelated mutation)
              (do (is (= "key" (:started result)))
                  (is (= 7 (get-in result [:context :reserve])))
                  (is (= [:new] (get-in result [:context :ids])))
                  (is (realized? p)))
              (do (is (= :stale (get-in result [:context :status])))
                  (is (not (realized? p)))))
            (is (thrown? Exception (take! s))))))
      (finally (.shutdownNow exec)))))

(deftest trace-is-read-only
  (let [events (atom [])
        journal {:remember (fn [_] {:id :private :tokens 5})}
        attach #(observer/observe journal %)
        port (attach (fn [type fields] (swap! events conj (assoc fields :type type))))
        row {:id "private" :needs ["secret"] :text "private text" :readers ["private role"]}]
    (is (= {:id :private :tokens 5} ((:remember port) row)))
    ((:closed port))
    (is (= [:open :remember :closed] (mapv :action @events)))
    (is (= {:type :context :action :remember :id "E1" :tokens 5 :needs ["E2"]}
           (second @events)))
    (is (not (re-find #"private|secret" (pr-str @events))))
    (let [attempts (atom 0)
          errors (java.io.StringWriter.)]
      (binding [*err* errors]
        (let [fault (attach (fn [& _] (swap! attempts inc) (throw (java.io.IOException. "private"))))]
          (is (= {:id :private :tokens 5} ((:remember fault) row)))
          ((:closed fault))))
      (is (= 1 @attempts))
      (is (re-find #"replay incomplete" (str errors)))
      (is (not (str/includes? (str errors) "private"))))))

(deftest anonymous-isolated-sample
  (let [rows [(assoc (row :secret-id 10 [:secret-support]) :text "private body")
              (row :older 2 [])]
        sample #(view/sample! % rows :x "incumbent" "candidate")
        query (fn [{:keys [plan observations]}]
                (is (empty? observations))
                (is (not (re-find #"secret-|private body|:x\b|:older" plan)))
                (is (= [[0 "tool" true 10 1] [1 "tool" true 2 0]] (anonymous-rows plan)))
                {:plan {:incumbent [[1 0]] :candidate [[0 1]]}})]
    (is (= {:incumbent [:older :secret-id] :candidate [:secret-id :older]}
           (dissoc (sample query) :worker-ns)))
    (doseq [order [[0 0] [0] [0 1 2] [2 1] [-1 0] ["0" 1] [0 1.0] nil]]
      (is (= :permutation (:error (sample (constantly {:plan {:incumbent [[0 1]]
                                                              :candidate [order]}}))))))
    (is (= :evaluation (:error (sample (constantly {:error "private details"})))))
    (is (= :worker (:error (sample (fn [_] (throw (Exception. "private")))))))
    (is (= :capacity (:error (view/sample! nil (vec (repeat 513 (first rows))) :x "old" "new"))))
    (is (= :capacity (:error (view/sample! nil rows :x "old" (apply str (repeat 4097 "x"))))))))

(deftest one-global-permutation
  (let [rows (mapv #(assoc (row (keyword (str "hidden" %)) 590 []) :reported true :exit 0)
                   (range 512))
        order (mapv vec (partition-all 128 (reverse (range 512))))
        sample (fn [answer]
                 (view/sample!
                   (fn [{:keys [plan]}]
                     (is (= 512 (count (anonymous-rows plan))))
                     (is (not (str/includes? plan "hidden")))
                     {:plan {:incumbent answer}})
                   rows :x view/initial nil))]
    (is (= (mapv :id (rseq rows)) (:incumbent (sample order))))
    (doseq [bad [(assoc-in order [2 0] (get-in order [0 0]))
                 (pop order) (conj order []) (mapv vec (partition-all 64 (range 512)))
                 (vec (range 512))]]
      (is (= :permutation (:error (sample bad)))))
    (is (= :capacity
           (:error (view/sample! nil (mapv #(assoc % :kind (keyword (apply str (repeat 120 "k"))))
                                          rows) :x view/initial nil))))))

(deftest require-a-new-gain
  (let [decide (fn [a b old]
                 ((:compare @selectors) {:incumbent a :candidate b :required [:old :new] :seen old}))
        ready (fn [& ids] {:status :ready :ids (vec ids)})
        both (ready :old :new)]
    (is (= :validate (decide (ready :old) both [])))
    (is (= :retain (decide (ready :old) both [:old])))
    (is (= :keep (decide (ready :new) both [:old])))
    (is (= :keep (decide both both [])))
    (is (= :keep (decide (ready) (ready :new) [:old])))
    (is (= :keep (decide {:status :overflow} both [])))
    (is (= :keep (decide (ready) (assoc both :status :overflow) [])))))

(deftest scoped-source-and-safe-fallback
  (let [calls (atom 0)
        ctx {:select @selectors :roles #{"author" "worker"} :db (db) :measure bytes-used
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})
             :query (fn [_] (swap! calls inc) {:plan {:incumbent [[1 1]]}})}
        key ["author" "x"]
        current {:source "incumbent" :version 1}
        input {:subject "x" :before [{:role "user" :content "goal"}] :after [] :pins [] :limit 70}
        prompt (fn [reader req] (:context (turn/compose! ctx reader req)))
        offer (fn [version result]
                (turn/offer! ctx "author" {:id "ticket" :subject "x" :version version}
                             (merge {:text "test source" :finish-reason "stop"} result))
                (get @(:policies ctx) key))]
    (swap! (:policies ctx) assoc key current)
    (is (= current (offer 0 {})))
    (doseq [failure [{:truncated? true} {:finish-reason "length"} {:text ""}]]
      (is (some? (:offer (offer 1 {}))))
      (is (= (assoc current :last :incomplete) (offer 1 failure))))
    (is (= :whole (:path (prompt "author" input))))
    (doseq [[id text] [["early" "small"] ["late" (apply str (repeat 100 "x"))]]]
      (turn/remember! ctx {:id id :kind "tool" :text text :role "user"
                           :subject "x" :needs [] :readers ["author" "worker"]}))
    (is (= 0 (:version (prompt "worker" input))))
    (is (= 0 (:version (prompt "author" (assoc input :subject "y")))))
    (is (zero? @calls))
    (is (= {:ids [:early] :error :permutation :version 1}
           (select-keys (prompt "author" input) [:ids :error :version])))
    (is (= 1 @calls))))

(deftest counted-turn-over-the-trusted-controller
  (let [select @selectors
        ctx {:select select :roles #{"author" "worker"} :db (db) :measure bytes-used
             :withdrawn (atom #{}) :journal (atom []) :reserve 12 :policies (atom {})}
        add (fn [id kind text needs readers]
              (turn/remember! ctx {:id id :kind kind :text text :role "user"
                                   :subject "x" :needs needs :readers readers}))
        msg #(hash-map :role "user" :content %)
        input {:subject "x" :before [(msg "goal")] :after [(msg "board")] :pins [] :limit 70}
        prompt #(turn/compose! ctx "author" %)]
    (add "private" "solver" "Submit ready" [] ["worker"])
    (add "cause" "test" "opened" [] ["author"])
    (add "failed" "refutation" "rejected" ["cause"] ["author"])
    (is (= :whole (get-in (prompt input) [:context :path])))
    (add "noise" "tool" (apply str (repeat 4000 "x")) [] ["author"])
    (let [{:keys [messages context]} (prompt input)]
      (is (= :ranked (:path context)))
      (is (= 3 (:available context)))
      (is (= [:cause :failed] (:ids context)))
      (is (= ["goal" "opened" "rejected" "board"] (mapv :content messages)))
      (is (= (bytes-used messages) (:tokens context))))
    (is (thrown? Exception (add "cause" "test" "forgery" [] ["author"])))
    (is (thrown? Exception (add "secret" "test" "unknown" [] ["stranger"])))
    (is (= :missing (get-in (prompt (assoc input :pins ["private"])) [:context :status])))
    (is (= :overflow (get-in (prompt (assoc input :limit 20)) [:context :status])))
    (is (= :overflow (get-in (turn/compose! (assoc ctx :measure
                                                  #(if (> (count %) 2) 500 (bytes-used %)))
                                            "author" input) [:context :status])))
    (turn/retract! ctx ["cause"])
    (is (= [] (get-in (prompt input) [:context :ids])))
    (is (= :missing (get-in (prompt (assoc input :pins ["failed"])) [:context :status])))))

(deftest transport-briefing-keeps-the-accepted-source
  (let [query (-> (search/open-flow @library
                    "(flow:machine (data:record :next revision:query))")
                  (search/prepare-query :next))
        stale {:rejected 0 :remaining 99 :revisions 0 :green 1}
        reply (fn [status truncated]
                (query {:board stale
                        :receipt {:active "accepted source" :status status :truncated truncated
                                  :error "Bad offer" :revisions 1 :remaining 7 :rejected 2}}))
        exhausted (reply "invalid" true)
        invalid (reply "invalid" false)]
    (is (= {:green 1 :rejected 2 :revisions 1 :remaining 7} (:board exhausted)))
    (is (= "accepted source" (:active exhausted) (:active invalid)))
    (is (= :none (:validation-error exhausted)))
    (is (re-find #"budget ran out" (:diagnostic exhausted)))
    (is (= "Bad offer" (:validation-error invalid)))
    (is (re-find #"is active" (:diagnostic (reply "scheduled" false))))
    (is (re-find #"Review" (:diagnostic (reply "initial" false))))))
