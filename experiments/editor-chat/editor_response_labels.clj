(ns lain-harness.editor-response-labels
  (:require [clojure.string :as str]
            [lain-harness.connected-data :as data]
            [lain-harness.conversation-journal :as journal]
            [propagators.cells.cell :as cell]
            [propagators.ids :as ids]
            [propagators.network :as net]))

(defn- excerpt [text]
  (let [s (str/trim (str/replace (str text) #"\s+" " "))]
    (if (> (count s) 64) (str (subs s 0 63) "…") s)))

(defn- source-name [network {:keys [cell-name cell]}]
  (or cell-name
      (when-let [uuid (and network (string? cell) (parse-uuid cell))]
        (let [entry (net/network-env-lookup network (ids/->NodeId uuid))
              n (cell/cell-name entry)]
          (when (and (cell/cell? entry) (not (cell/anonymous-name? n)))
            (str n))))))

(defn- event-label [network {number :seq :keys [kind speaker text evidence channel status]}]
  (let [who (journal/speaker-label speaker)
        title (case kind
                :network-result "Network result"
                :user (str who "’s message")
                :assistant (str who "’s code")
                :execution (if (= :rejected status) "Execution error" "Execution result")
                :tool-call "Tool call"
                :tool-output (str (if (= :cli channel) "CLI" (some-> channel name)) " output")
                :cli-update "CLI feedback"
                :execution-feedback "Compiler feedback"
                :document-page "Reference page"
                :environment "Session instructions"
                (name kind))
        sample (when (#{:user :assistant :execution :tool-call :tool-output} kind) (excerpt text))
        cell (source-name network evidence)]
    (str title (when (seq sample) (str " “" sample "”"))
         " (#" number (when cell (str " · source cell " cell)) ")")))

(defn- database-receipt [op result ref-label]
  (let [claims (if (= :indexed (:status result)) [result] (:claims result))
        claims-text (for [{:keys [source target relation description]} claims]
                (str (ref-label source) " —" (str relation) "→ " (ref-label target)
                     (when description (str " · " description))))
        links-text (for [{:keys [direction relation event]} (:journal-links result)]
                     (str (name direction) " " (name relation) " · " (ref-label event)))
        edges (concat claims-text links-text)]
    (str "\ncontext:" (name op) " " (pr-str result)
         (when (seq edges) (str "\n" (str/join "\n" edges))))))

(defn- dependency-text [event by-id by-seq responses turns]
  (let [ref-label #(get by-seq % (str "Unresolved event (#" % ")"))
        parents (fn [e] (str/join ", " (map #(or (by-id %) (str "Unresolved event " %)) (:depends-on e))))
        refs (fn [nums] (if (seq nums) (str/join ", " (map ref-label nums)) "none"))]
    (str "Dependencies for " (ref-label (:seq event)) "\nDirect parents: " (parents event)
         (apply str
           (for [e (get responses (:origin event)) :when (<= (:seq e) (:seq event))
                 :let [d (:dependencies (get turns (:message-id e)))]]
             (str "\n" (ref-label (:seq e)) " follows " (parents e)
                  (when d
                    (str (if (= :editor-fallback (:mode d)) " · editor history fallback" " · archive")
                         "\nSelected evidence: " (refs (:selected d))
                         "\nEvidence read: " (refs (:read d))
                         (when (:operation d)
                           (database-receipt (:operation d) (:result d) ref-label))))))))))

(defn transcript [network events turns]
  (let [by-seq (into {} (map (fn [e] [(:seq e) (event-label network e)])) events)
        by-id (into {} (map (fn [e] [(:id e) (by-seq (:seq e))])) events)
        responses (group-by (comp first :depends-on) (filter #(= :assistant (:kind %)) events))
        messages (keep (fn [{:keys [kind message-id turn-key observed-at text speaker] :as event}]
                         (case kind
                           (:user :network-result) {:label (journal/speaker-label speaker) :text text :observedAt observed-at}
                           :assistant (let [thinking (:thinking (get turns message-id))]
                                        (when (and (string? thinking) (not (str/blank? thinking)))
                                          {:label "Thinking" :text thinking :observedAt observed-at}))
                           :execution (when-let [turn (get turns (or turn-key message-id))]
                                        {:label (journal/speaker-label speaker) :text (str (:text turn) "\n\n" (dependency-text event by-id by-seq responses turns)) :observedAt observed-at})
                           nil))
                       events)
        completed (into #{} (keep #(when (= :execution (:kind %)) (:message-id %))) events)]
    {:entries (vec messages)
     :pending (boolean (some #(and (journal/request-event? %) (not (completed (or (some-> (:id %) str) (:message-id %))))) events))}))

(defn transcript-operator []
  (data/observation-operator 'editor:transcript (fn [network [events turns]] (transcript network events turns))
                             identity (fn [_ _ _] []) false))

(defn primitive-bindings []
  [['editor:named-history (transcript-operator)]])
