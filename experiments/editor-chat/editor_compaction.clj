(ns lain-harness.editor-compaction
  "Journal and resume editor turns on document and CLI receipts."
  (:require [clojure.string :as str]
            [lain-harness.session-context :as context]
            [lain-harness.editor-turns :as turns]
            [lain-harness.conversation-journal :as journal]
            [propagators.cells.value :as value]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.runtime.declaration-effects :as declarations]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.datastructures.reducer-cell :as reducer]
            [propagators.experimental.temporal-behavior :as temporal]
            [propagators.datastructures.support-collection :as collection]
            [propagators.experimental.ttms-publication :as publication]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.propagator :as prop]
            [propagators.stdlib.supported-procedure :as supported]))

(defn- inbox-items [inbox]
  (map :car (take-while #(and (map? %) (contains? % :car)) (iterate :cdr inbox))))

(defn- updates-for [events id]
  (filter #(and (#{:document-page :cli-update :execution-feedback} (:kind %)) (= id (:origin %))) events))

(defn- request-id [origin pages]
  (if (seq pages) (str origin "/update/" (count pages)) (str origin)))

(defn visible-events [events origin]
  ;; Users may already be queued while the current response is in flight.
  (let [allowed (into #{origin} (comp (take-while #(not= origin (:id %)))
                                      (filter journal/request-event?) (map :id)) events)]
    (second
     (reduce (fn [[ids visible] e]
               (if (or (allowed (:id e)) (= :environment (:kind e))
                       (some ids (:depends-on e)))
                 [(conj ids (:id e)) (conj visible e)]
                 [ids visible]))
             [#{} []] events))))

(defn- journal-page [events origin {:keys [op id offset]}]
  (let [visible (visible-events events origin)]
    (cond
      (not (nat-int? offset)) {:error "Expected a nonnegative offset."}
      (= :index op)
      (let [items (take 9 (drop-while #(< (:seq %) offset) visible))]
        {:events (journal/index (take 8 items)) :next (:seq (nth items 8 nil))})
      :else
      (if-let [e (some #(when (= id (:id %)) %) visible)]
        (let [t (str (:text e)) n (.codePointCount t 0 (count t))]
          (if (> offset n) {:error "Offset exceeds event length."}
            (let [end (min n (+ offset 2048))]
              (assoc (first (journal/index [e])) :offset offset :next (when (< end n) end)
                     :text (subs t (.offsetByCodePoints t 0 offset) (.offsetByCodePoints t 0 end))))))
        {:error "Unknown event in this turn."}))))

(defn- context-records [network port]
  (when port
    (:records (reducer/reduced-result (net/network-cell-strongest network port)))))

(defn- publish-context []
  (let [networks (delay (temporal/source-networks))]
    (op/propagator-operator
     {:name 'editor:publish-context
      ;; The snapshot also changes when a nested result field becomes available.
      :input-selector (fn [[label source snapshot _] _ _] [label source snapshot])
      :output-selector (fn [[_ _ _ target] _] target)
      :activate
      (fn [network [label-cell source _snapshot] [target] _]
        (let [label (connected/payload (net/network-cell-strongest network label-cell))
              result (connected/freeze network (net/network-cell-strongest network source))]
          (when (and (or (keyword? label) (string? label)) (not= connected/pending result))
            (let [evidence (journal/evidence network source)
                  event {:label label :text (if (string? result) result (pr-str result)) :evidence evidence}
                  records (context-records network target)
                  wire [(:cell evidence) label]
                  previous (first (filter #(= wire (first (:id %))) (rseq (vec records))))]
              (when (not= event (:value previous))
                (let [n (inc (count records))
                      point (temporal/occurrence [wire n] n event)
                      slots (temporal/merge-source {} {:evidence (collection/content {:base point :support #{}})})]
                  [(message target (temporal/update-value target @networks slots))]))))))})))

(defn- accept-context [events run records]
  (let [seen (into #{} (comp (filter #(= :network-result (:kind %))) (map :message-id)) events)]
    (reduce (fn [acc {:keys [id value]}]
              (journal/append acc run {:channel :network :kind :network-result :speaker :environment
                                       :message-id id :evidence (:evidence value)
                                       :text (str (:label value) " = " (:text value))}))
            events (remove #(seen (:id %)) records))))

(defn- feedback-tools [records]
  (let [tools (mapv #(select-keys % [:op :args :result :id]) records)
        commands (filter #(= :cli (:op %)) tools)]
    (mapv
     (fn [{:keys [op args result] :as tool}]
       (let [[path body] args]
         (if (and (= :write op) (string? path) (string? body)
                  (or (re-find #"(?i)\.(py|sh|bash|js|mjs|rb|pl|ps1)$" path)
                      (.startsWith body "#!"))
                  (string? result)
                  (or (.startsWith result "exit 0\n") (.endsWith result " written")))
           (assoc tool :execution-note
                  (cond
                    (some #(str/includes? (str (:result %))
                                                     (str "can't open file '" path "'")) commands)
                    (str "The interpreter could not open " path ". That execution attempt failed.")
                    (empty? commands)
                    (str "Wrote " path ". No execution recorded for this version in this turn.")
                    :else
                    (str "Wrote " path ". Check the command output for execution results.")))
           tool)))
     tools)))

(defn- chronicle []
  (op/propagator-operator
   {:name 'editor:chronicle
    :activate
    (fn [network [run-cell context semi codex fixture turns context-events] [out] _]
      (let [read-cell #(connected/freeze network (net/network-cell-strongest network %))
            prior (net/network-cell-strongest network out)
            events (if (value/nothing? prior) [] (connected/payload prior))
            run (read-cell run-cell)
            instructions (read-cell context)
            reports (read-cell turns)]
        (when (and (string? run) (string? instructions) (map? reports))
          (let [accept journal/append
                environment (accept events run {:channel :session :kind :environment
                                                :message-id "role" :speaker :lain :text instructions
                                                :evidence (journal/evidence network context)})
                incoming (reduce (fn [acc [channel cell]]
                                   (reduce (fn [acc {:keys [id payload]}]
                                             (accept acc run (journal/user-event channel id payload
                                                                               (journal/evidence network cell))))
                                           acc (inbox-items (read-cell cell))))
                                 (accept-context environment run (context-records network context-events))
                                 [[:semi semi] [:codex codex] [:fixture fixture]])
                existing (into #{} (map :id) incoming)
                updated
                (reduce (fn [acc {:keys [id kind]}]
                          (if-let [turn (and (journal/request-kind? kind)
                                             (not (existing (journal/event-id run :soul :execution (str id))))
                                             (get reports (request-id id (updates-for acc id))))]
                            (let [origin id
                                  pages (updates-for acc origin)
                                  message-id (request-id origin pages)
                                  page (if-let [query (get-in turn [:document-page :journal-query])]
                                         (journal-page acc origin query) (:document-page turn))
                                  tools (feedback-tools (:tools turn))
                                  repair? (or (= :rejected (:status turn)) (:reply-diagnostic turn)
                                              (:contradiction? turn))
                                  progress? (and (contains? turn :replied?) (not (:replied? turn)))
                                  update-kind (cond repair? :execution-feedback page :document-page
                                                    (seq tools) :cli-update progress? :execution-feedback)
                                  continue? (or repair? page (seq tools) progress?)
                                  evidence (journal/evidence network turns)
                                  reply-id (journal/event-id run :soul :assistant message-id)
                                  acc (accept acc run {:channel :soul :kind :assistant :speaker :lain
                                                       :message-id message-id :intermediate? (boolean continue?) :text (or (:source turn) "")
                                                       :depends-on (cond-> [id] (seq pages) (conj (:id (last pages)))) :evidence evidence})
                                  [acc links]
                                  (reduce (fn [[acc links] {:keys [id op args result evidence]}]
                                            (let [tool-id (str message-id ":" id)
                                                  call-id (journal/event-id run :soul :tool-call tool-id)
                                                  output-id (journal/event-id run op :tool-output tool-id)]
                                              [(-> acc
                                                   (accept run {:channel :soul :kind :tool-call :speaker :lain
                                                                :message-id tool-id :text (pr-str [op args])
                                                                :depends-on [origin reply-id]
                                                                :evidence evidence})
                                                   (accept run {:channel op :kind :tool-output
                                                                :speaker (if (= :cli op) :cli :unknown)
                                                                :message-id tool-id :text result
                                                                :depends-on [call-id] :evidence evidence}))
                                               (conj links output-id)]))
                                          [acc [reply-id]] (:tools turn))]
                              (accept acc run {:channel :soul :kind (if continue? update-kind :execution)
                                               :speaker (if continue? (if (= :cli-update update-kind) :cli :environment) :lain)
                                               :origin origin :turn-key message-id :message-id (if continue? message-id (str origin)) :status (:status turn)
                                               :text (cond
                                                       repair? (pr-str {:diagnostic (or (:reply-diagnostic turn) (:observation turn))
                                                                        :admitted-forms (:forms turn) :failed-source (:source turn)
                                                                        :completed-tools tools})
                                                       page (pr-str (cond-> page (seq tools) (assoc :completed-tools tools)))
                                                       (seq tools) (pr-str tools)
                                                       :else (:observation turn)) :depends-on links :evidence evidence}))
                            acc)) incoming incoming)]
            (when (not= events updated)
              [(message out (collection/content (publication/next-source-datum out prior updated :active)))])))))}))

(defn- feedback-message [pages]
  {:role "user"
   :content (str "Session feedback for your current task, in acceptance order:\n"
                 (pr-str (mapv #(select-keys % [:kind :speaker :id :text :depends-on]) pages))
                 "\nContinue from the latest result. Completed tool calls have already run. "
                 "On rejection repair the source. When finished, emit (reply VALUE) with one argument.")})

(defn- request-messages [history pending pages]
  (let [prior (mapv journal/provider-message history)
        current (journal/provider-message pending)
        full (cond-> (conj prior current) (seq pages) (conj (feedback-message pages)))]
    (if (context/within-window? full)
      full
      (let [latest (last pages)
            ;; An individual receipt may itself be larger than the window.
            latest (when latest (if (> (count (:text latest)) 8192)
                                  (assoc latest :text (str "Large receipt. Read its exact text with (journal:read "
                                                           (:id latest) " 0).")) latest))
            latest-message (when latest (feedback-message [latest]))
            outputs (take-last 8 (filter #(= :tool-output (:kind %)) history))
            hint {:role "system"
                  :content (str "Earlier context was compacted. Inspect event IDs, speakers and dependencies with "
                                "(journal:index 0), or from a journal sequence number. Read original text with "
                                "(journal:read EVENT-ID 0). Follow :next for further pages."
                                (when (seq outputs)
                                  (str " Recent output references: " (pr-str (journal/index outputs)))))}
            systems (filterv #(= "system" (:role %)) prior)
            pinned (if (seq systems)
                     (update-in systems [0 :content] str "\n\n" (:content hint))
                     [hint])]
        (context/compact prior current (mapv #(feedback-message [%]) (butlast pages)) latest-message pinned)))))

(defn- next-request [events]
  (let [completed (into #{} (keep #(when (= :execution (:kind %)) (:message-id %))) events)
        users (filter journal/request-event? events)
        served (take-while #(completed (str (:id %))) users)]
    (if-let [pending (first (drop (count served) users))]
      (let [id (:id pending)
            ;; Earlier replies may have arrived after this user event. Keep the
            ;; current question last without letting later queued users leak in.
            served-ids (into #{} (map :id) served)
            eligible (reduce (fn [ids event]
                               (if (or (= :environment (:kind event))
                                       (some ids (:depends-on event)))
                                 (conj ids (:id event))
                                 ids))
                             served-ids events)
            history (filter #(and (eligible (:id %)) (not (:intermediate? %))
                                  (not (#{:document-page :cli-update :execution-feedback} (:kind %)))) events)
            pages (updates-for events id)
            prior-id (some-> served last :id str)
            prior-finish (when prior-id
                           (some #(when (and (= :execution (:kind %)) (= prior-id (:message-id %)))
                                    (:observed-at %)) events))
            started (when-let [accepted (:observed-at pending)]
                      (apply max (map #(.toEpochMilli (java.time.Instant/parse %))
                                      (remove nil? [accepted prior-finish]))))]
        {:version (+ 1 (count served) (count (filter #(#{:document-page :cli-update :execution-feedback} (:kind %)) events)))
         :packet (cond-> {:id (request-id id pages) :messages (request-messages history pending pages)}
                   started (assoc :deadline-at-ms (+ started (Long/getLong "lain.agent.deadline-ms" 7200000))))})
      {:version 0})))

(defn- request-operator []
  (let [base (supported/from-primitive
              (prop/primitive-propagator 'editor:next-request
                                         #(if (value/unusable? %) % (next-request %))))]
    (op/operator-closure
     {:name 'editor:next-request
      :application-installer
      (fn [network [events] output _]
        (let [[installed props selected] (supported/install base network [events] output)]
          [(declarations/register-props installed props) props selected]))})))

(defn history-bindings []
  [['editor:publish-context (publish-context)]
   ['journal:index (connected/primitive 'journal:index (fn [offset] {:document-page {:journal-query {:op :index :offset (connected/payload offset)}}}))]
   ['journal:read (connected/primitive 'journal:read (fn [id offset] {:document-page {:journal-query {:op :read :id (connected/payload id) :offset (connected/payload offset)}}}))]
   ['editor:chronicle (chronicle)]
   ['editor:next-request (request-operator)]
   ['editor:speakers (connected/primitive 'editor:speakers (constantly journal/speakers))]
   ['editor:run-id
    (reify ops/Operator
      (as-propagator-operator [_ name {:keys [run-id]}]
        (connected/primitive name (constantly (str run-id)))))]])

(defn primitive-bindings []
  (into [] cat [(history-bindings) (turns/execution-bindings)
                (turns/transcript-bindings) (turns/tool-bindings)]))
