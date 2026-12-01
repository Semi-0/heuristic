(ns lain-harness.editor-chat-history
  "Record completed model responses and project them into the editor textbox."
  (:require [lain-harness.connected-data :as data]
            [lain-harness.editor-response-labels :as labels]
            [lain-harness.value-metadata :as metadata]
            [clojure.string :as str]
            [propagators.cells.value :as value]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.datastructures.support-collection :as collection]
            [propagators.experimental.ttms-publication :as publication]
            [propagators.message :refer [message]]
            [propagators.network :as net]))

(defn- result-text [network reference]
  (if-not reference
    "No result cell for the final form."
    (let [v (data/unpack (net/network-cell-strongest network reference))]
      (cond
        (value/nothing? v) "Waiting for input."
        (value/contradiction? v) "Contradictory result."
        (= :callable (metadata/kind v)) "Callable network."
        (string? v) v
        :else (binding [*print-length* 60 *print-level* 8]
                (pr-str (connected/freeze network v)))))))

(defn- outcome [network response receipt]
  (let [forms (:accepted-forms receipt)
        source (:text response)
        result (if (= :admitted (:status receipt))
                 (if (seq forms)
                   (result-text network (:source-result-reference (peek forms)))
                   "No executable forms were returned.")
                 (str "Execution failed after " (count forms) " admitted form(s). "
                      (or (get-in receipt [:details :message]) (:error response)
                          (:message (peek (:receipts receipt))) (:message receipt)
                          (pr-str (:error (peek (:receipts receipt)))))))
        last-cell (:source-result-reference (peek forms))
        page (when (and last-cell (= :admitted (:status receipt)))
               (:document-page (data/unpack (net/network-cell-strongest network last-cell))))
        source-label (if (= :rejected (:status receipt)) "Submitted Lain" "Executed Lain")]
    {:text (if (str/blank? source) result (str result "\n\n" source-label "\n" source))
     :dependencies (:dependencies response) :source source :thinking (:thinking response) :document-page page :observation result :status (:status receipt) :forms (count forms) :tools (:tools receipt)}))

(defn record-execution []
  (op/propagator-operator
   {:name 'editor:record-execution
    :input-selector (fn [[response receipt _] _ _] [response receipt])
    :output-selector (fn [[_ _ archive] _] archive)
    :activate
    (fn [network [response receipt] [archive] _]
      (let [strong #(net/network-cell-strongest network %)
            reply (data/unpack (strong response))
            report (data/unpack (strong receipt))
            id (:request-id reply)
            prior (strong archive)
            turns (data/unpack prior)]
        (when (and (string? id) (= id (:response report)) (map? turns)
                   (#{:admitted :rejected} (:status report)) (not (contains? turns id)))
          [(message archive (collection/content
                             (publication/next-source-datum
                              archive prior (assoc turns id (outcome network reply report)) :active)))])))}))

(def transcript-operator labels/transcript-operator)

(defn primitive-bindings []
  [['editor:record-response (record-execution)]
   ['editor:chat-history (transcript-operator)]])
