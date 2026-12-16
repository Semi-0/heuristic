(ns lain-harness.editor-turns
  "Journal and resume editor turns on document and CLI receipts."
  (:require [propagators.compiler-2.runtime.boundary.effects :as effects]
            [lain-harness.connected-data :as data]
            [lain-harness.conversation-journal :as journal]
            [lain-harness.soul-session :as soul]
            [clojure.string :as str]
            [propagators.cells.value :as value]
            [propagators.compiler-2.runtime.session.state :as state]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.network :as net]))

(defn history-bindings []
  ((requiring-resolve 'lain-harness.editor-compaction/history-bindings)))

(defn- history-entry [{:keys [source observation status]}]
  (let [feedback (str "Runtime " (name status) ": " observation)]
    {:text (str source "\n" (str/join "\n" (map #(str ";; " %) (str/split-lines feedback))))}))

(defn execution-bindings []
  (conj (vec (soul/facility-bindings (state/runtime-compiler-env) (atom []) true))
        ['editor:history (data/observation-operator
                          'editor:history (fn [_ [turns]] (update-vals turns history-entry))
                          identity (fn [_ _ _] []) false)]
        ['editor:record-execution ((requiring-resolve 'lain-harness.editor-chat-history/record-execution))]))

(defn transcript-bindings []
  [['editor:transcript ((requiring-resolve 'lain-harness.editor-chat-history/transcript-operator))]])

(def ^:private workspace-tools
  '{file:read :read file:write :write cli:run :cli workspace:compile :compile web:fetch :web-fetch})

(defn- tool-effects [network report]
  (let [selected (into #{} (mapcat :new-effects) (:accepted-forms report))]
    (->> (effects/outbox-effects network)
         (filter #(and (selected (:boundary/id %)) (ops/callback-request? %)
                       (ops/eligible? network %)
                       (workspace-tools (nth (:boundary/id %) 2 nil))))
         (sort-by (comp pr-str :boundary/id)))))

(defn- settled [network [report]]
  (let [receipts (mapv (fn [{id :boundary/id receipt :boundary/receipt-id payload :boundary/payload}]
                         {:id (str receipt)
                          :op (workspace-tools (nth id 2))
                          :args (:arguments payload)
                          :result (data/unpack (net/network-cell-strongest network receipt))
                          :evidence (journal/evidence network receipt)})
                       (tool-effects network report))]
    (if (some #(value/nothing? (:result %)) receipts)
      connected/pending
      (assoc report :tools receipts))))

(defn tool-bindings []
  [['editor:settled-receipt
    (data/observation-operator 'editor:settled-receipt settled identity
      (fn [network _ [report]] (map :boundary/receipt-id (tool-effects network report))) true)]])

(defn primitive-bindings []
  (into [] cat [(history-bindings) (execution-bindings) (transcript-bindings) (tool-bindings)]))
