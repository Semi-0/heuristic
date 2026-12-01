;; Run from the compiler runtime checkout. The launcher supplies the harness classpath.
(require '[clojure.java.io :as io] '[clojure.string :as str] '[clojure.edn :as edn]
         '[lain-harness.soul-session :as soul] '[lain-harness.binding-struct :as bindings]
         '[lain-harness.conversation-journal :as journal] '[lain-harness.blazux :as provider]
         '[propagators.compiler-2.language.reader :as reader]
         '[propagators.compiler-2.session :as session] '[propagators.compiler-2.session.host :as host]
         '[propagators.compiler-2.session.connected :as connected]
         '[propagators.datastructures.reducer-cell :as reducer] '[propagators.network :as net])

(def root (io/file (System/getenv "LAIN_HARNESS_ROOT")))
(def experiment (io/file root "experiments/context-attention"))
(def editor (io/file root "experiments/editor-chat"))
(doseq [module ["editor_model_io" "editor_turns" "editor_compaction" "editor_dependency_worker" "editor_cell_results"
                "subworld_editor" "editor_dispatch_world"]]
  (load-file (str (io/file editor (str module ".clj")))))
(alias 'world 'lain-harness.editor-dispatch-world)

(def tasks
  {:history "Find the release word in the earlier journal entry about shipment Alder. Reply with just the word."
   :attention "The live cell stock holds a count. Publish just the numeric shortfall whenever stock is below 10. Normal stock should stay quiet. Leave this working after your reply."
   :world "Fork an unchanged child of the root. From that child, try a new policy for this session: use the archive for timed checks and chronological messages otherwise. Test a timed and an ordinary case in the child before adopting it. Keep the parent available."})

(defn prompt [arm]
  (str/join "\n" (for [file ["editor-system.txt" "lain-language.txt" "editor-world.txt" "editor-context.txt"]]
                    (slurp (if (and (= arm :baseline) (#{"editor-world.txt" "editor-context.txt"} file))
                             (io/file experiment "baseline" file) (io/file editor "prompts" file))))))

(defn observed [owner sym] (connected/payload (session/binding-value (host/current-session owner) sym)))

(defn definitions [names]
  (let [forms (edn/read-string (str "[" (slurp (io/file root "lib/editor-session.lain")) "]"))]
    (str/join "\n" (map pr-str (filter #(and (= 'define (first %)) (names (second %))) forms)))))

(defn install! [owner entries reads]
  (host/extend! owner (soul/extension owner (atom [])))
  (host/extend-source! owner "(load-lain \"propagators/compiler_2/runtime/lain/combinator.lain\")")
  (host/extend! owner (session/session-extension
                        {:id :probe :primitives (concat (bindings/primitive-bindings)
                         (lain-harness.editor-compaction/history-bindings)
                         (let [journal-page @#'lain-harness.editor-cell-results/journal-page]
                           (with-redefs-fn {#'lain-harness.editor-cell-results/journal-page
                                            (fn [& args]
                                              (let [page (apply journal-page args)]
                                                (when (= :read (connected/payload (second args)))
                                                  (swap! reads conj (get-in page [:document-page :id])))
                                                page))}
                             lain-harness.editor-cell-results/primitive-bindings))
                         (world/primitive-bindings))}))
  (host/extend-source! owner (definitions '#{editor:context-events context:input reply}))
  (host/extend-source! owner "(define stock (let-cell [port] port)) (define archive (let-cell [port] port))
    (define idx (network [offset] (result:journal-page archive :index :unused offset)))
    (define read-entry (network [id offset] (result:journal-page archive :read id offset)))
    (define child (lexical-child (env:extend (empty-env) (env:struct :stock stock :reply reply :|> |>
      :context:input context:input :premise-input premise-input :premise-retract premise-retract
      :journal:index idx :journal:read read-entry :result:get result:get :result:value result:value
      :world:neighbors world:neighbors :world:spawn world:spawn :world:rewrite world:rewrite :world:inspect world:inspect :world:run world:run :world:use world:use))))")
  (host/publish-input! owner (fn [s] [(session/publication-input (session/binding-cell s 'archive) entries)])))

(defn execute! [owner turn source]
  (let [child (observed owner 'child) file (str "response-" turn ".lain")
        extension (session/session-extension {:id [:answer turn] :target (:id child) :frames (:frames child)
                                              :files {file source}})]
    (host/extend! owner extension)
    (let [s (host/current-session owner) n (session/network s)]
      (connected/freeze n (net/network-cell-strongest n (session/source-result-cell s file))))))

(defn fixture [seed]
  (let [word (subs (str (java.util.UUID/nameUUIDFromBytes (.getBytes (str "alder/" seed) "UTF-8"))) 0 8)
        notes (cond-> ["Birch release word: amber." (str "Alder release word: " word ".")]
                (odd? seed) reverse)
        entries (reduce (fn [events [i text]]
                          (let [accepted (journal/append events "probe" (journal/user-event :fixture i text nil))
                                origin (:id (peek accepted))]
                            (journal/append accepted "probe"
                              {:channel :soul :speaker :lain :kind :execution :origin origin
                               :depends-on [origin] :message-id (str origin) :text "Recorded."})))
                        [] (map-indexed vector notes))
        target (first (filter #(str/starts-with? (:text %) "Alder") entries))]
    {:word word :entries entries :row (:seq target) :target (:id target)}))

(defn score [checks]
  {:checks checks :passed (every? true? (vals checks))})

(defn stock-events! [owner inputs]
  (mapv (fn [x]
          (host/publish-input! owner
            (fn [s] [(session/publication-input (session/binding-cell s 'stock) x)]))
          (let [records (:records (reducer/reduced-result (observed owner 'editor:context-events)))]
            (mapv #(select-keys (:value %) [:label :text]) records)))
        inputs))

(defn published-values [events] (mapv #(mapv :text %) events))

(defn publications! [owner seed floor]
  (let [low (- floor 2 (mod seed 4))
        inputs [(+ floor 2) low low (inc floor) (dec low)]
        counts (published-values (stock-events! owner inputs))
        d (str (- floor low))]
    (assoc (score {:quiet-on-normal (empty? (first counts))
                   :first-shortfall (= [d] (second counts))
                   :quiet-on-replay-and-recovery (= [d] (nth counts 2) (nth counts 3))
                   :later-shortfall (= [d (str (- (inc floor) low))] (last counts))})
           :inputs inputs :observed counts)))

(defn child-from [op commands]
  (some #(when (= op (:op %)) (:child (:result %))) commands))

(defn control [task turn {:keys [row word]} commands]
  (let [child (child-from :rewrite commands)]
    (case task
      :history (case turn 0 (str "(journal:read " row " 0)") (str "(reply " (pr-str word) ")"))
      :attention "(context:input :shortfall (switch (- 10 stock) (< stock 10))) (reply \"ready\")"
      :world (case turn
               0 "(world:spawn \"w0\")"
               1 (str "(world:rewrite " (pr-str (child-from :spawn commands))
                      " (network [feedback timed-check] (if timed-check \"archive\" \"direct\")))")
               2 (str "(world:run " (pr-str child) " false true)")
               3 (str "(world:run " (pr-str child) " false false)")
               4 (str "(world:use " (pr-str child) ")")
               "(reply \"ready\")"))))

(defn world-check [state commands]
  (let [active @(:active state)
        prior (take-while #(not= :use (:op %)) commands)
        clone (child-from :spawn prior)
        rewritten (child-from :rewrite prior)
        tested? (fn [timed expected] (some #(and (= :run (:op %)) (= rewritten (:world %))
                                  (= timed (second (:args %))) (= expected (:route (:result %)))) prior))
        ;; Dispatch a fresh ordinary request and inspect the receipt recorded by the real router.
        event {:id :next :kind :user :text "Return one."}
        packet {:version 1 :packet {:id ":next" :messages [{:role "system" :content "fixture"}]}}]
    (world/route state packet [event])
    (let [dispatch (select-keys (get @(:dispatches state) ":next") [:world :route])]
      (assoc (score {:inherited-root (boolean (and clone (= "w0" (get @(:parents state) clone))
                                                        (= world/root (world/action state :inspect clone nil))))
                     :rewrote-child (boolean (and rewritten clone (= clone (get @(:parents state) rewritten))))
                     :timed-case-tested (boolean (tested? true "archive"))
                     :ordinary-case-tested (boolean (tested? false "direct"))
                     :all-routes-correct (every? true? (for [feedback [true false] timed [true false]]
                                           (= (if timed "archive" "direct")
                                              (:route (world/action state :run active [feedback timed])))))
                     :child-served-next-request (and (= rewritten active) (= dispatch {:world active :route "direct"}))
                     :parent-preserved (= world/root (world/action state :inspect "w0" nil))})
             :dispatch dispatch))))

(defn attempt [mode arm task seed send! & [{:keys [note floor fresh-worlds require-reply?]
                                           :or {floor 10 fresh-worlds 0}}]]
  (let [owner (host/open! (session/create-session)) state (world/state) fixture (fixture seed) reads (atom #{})
        instruction (cond-> (tasks task)
                      (= task :attention) (str/replace "below 10" (str "below " floor))
                      require-reply? (str " You have eight turns including your final reply."
                                          (when-not (= task :history) " Finish with a brief sentence stating what you set up.")))
        messages [{:role "system" :content (cond-> (prompt arm) note (str "\nYour retained note:\n" note))}
                  {:role "user" :content instruction}]]
    (try
      (install! owner (:entries fixture) reads)
      (when (= task :world)
        (dotimes [_ fresh-worlds] (world/action state :spawn "w0" nil)))
      (loop [messages messages trace [] commands []]
        (let [turn (count trace)
              answer (case mode
                       :live (send! {:messages messages :cancelled? (constantly false)})
                       :control {:finish-reason "stop" :text (control task turn fixture commands)}
                       :negative {:finish-reason "stop"
                                  :text (case task
                                          :history (str "(reply " (pr-str (:word fixture)) ")")
                                          :attention "(context:input :shortfall (- 10 stock))"
                                          :world (if (< turn 2) (control task turn fixture commands) "(reply \"adopted\")"))})
              source (:text answer)
              row (select-keys answer [:text :finish-reason :usage])]
          (if (not= "stop" (:finish-reason answer))
            {:task task :arm arm :seed seed :passed false :failure :incomplete-generation
             :trace (conj trace row) :commands commands}
            (let [result (try (execute! owner turn source)
                              (catch Exception e {:error (ex-message e)}))
                  page (:document-page result) cmd (:dispatch-world page)
                  receipt (when cmd (try (world/action state (:op cmd) (:world cmd) (:form cmd))
                                         (catch Exception e {:error (ex-message e)})))
                  commands (cond-> commands cmd (conj {:op (:op cmd) :world (:world cmd) :args (:form cmd) :result receipt}))
                  feedback (or receipt page (:error result))
                  trace (conj trace (assoc row :feedback feedback :result (if feedback :feedback (pr-str result))))]
              (if (and feedback (< (count trace) 8))
                (recur (conj messages {:role "assistant" :content source}
                             {:role "user" :content (str "Session feedback: " (pr-str feedback))}) trace commands)
                (let [score (case task
                              :history (score {:read-source (contains? @reads (:target fixture))
                                               :correct-word (= (:word fixture) result)})
                              :attention (publications! owner seed floor)
                              :world (world-check state commands))
                      explicit? (when (and require-reply? (nil? feedback) (string? result) (not (str/blank? result)))
                                  (let [form (last (reader/source-forms source))]
                                    (and (seq? form) (= 'reply (first form)))))]
                  (cond-> {:task task :arm arm :seed seed :passed (boolean (and (nil? feedback) (:passed score) (or (not require-reply?) explicit?)))
                   :score score :trace trace :commands commands}
                    require-reply? (assoc :explicit-reply (boolean explicit?) :reply (when explicit? result)))))))))
      (finally (host/close! owner)))))

(case (first *command-line-args*)
  ("repair-stock" "deliver-stock") (load-file (str (io/file experiment "repair_stock.clj")))
  "feedback"
  (load-file (str (io/file experiment "feedback.clj")))
  (let [[mode-name seed-str task-name] *command-line-args* mode (keyword mode-name) seed (parse-long (or seed-str "42"))
        _ (assert (#{:control :negative :live} mode))
        selected-tasks (if task-name [(keyword task-name)] [:history :attention :world])
        _ (assert (every? tasks selected-tasks) "Unknown benchmark task")
        send! (when (= mode :live) (provider/completion-transport (merge provider/sampling-defaults lain-harness.editor-model-io/sampling)))
        arms (if (odd? seed) [:revised :baseline] [:baseline :revised])
        results (doall (for [arm arms task selected-tasks]
                         (let [r (attempt mode arm task seed send!)]
                           (prn (assoc r :mode mode))
                           (flush)
                           r)))]
    (shutdown-agents)
    (when (and (not= mode :live) (not-every? #(= (= mode :control) (:passed %)) results)) (System/exit 1))))
