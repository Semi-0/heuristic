(ns lain-harness.editor-conversation
  "Editor chat data adapters. The Lain network wires its public ingress and model."
  (:require [lain-harness.connected-data :as data]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.datastructures.support-collection :as collection]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.experimental.ttms-publication :as publication]))

(defn- next-request [inbox replies context]
  (loop [tail inbox messages (if (seq context) [{:role "system" :content context}] []) version 1]
    (when (map? tail)
      (let [{:keys [id payload]} (:car tail)
            history (conj messages {:role "user" :content payload})]
        (when (and (string? id) (string? payload))
          (if-let [reply (get replies id)]
            (recur (:cdr tail)
                   (if (:error reply) messages
                       (conj history {:role "assistant" :content (:text reply)})) (inc version))
            {:version version :packet {:id id :messages history}}))))))

(defn- select-request []
  (op/propagator-operator
   {:name 'chat:next
    :activate (fn [network [inbox replies context] [out] _]
                (let [read-cell #(connected/freeze network (net/network-cell-strongest network %))
                      archive (read-cell replies) prompt (read-cell context)]
                  (when (and (map? archive) (string? prompt))
                    (when-let [request (next-request (read-cell inbox) archive prompt)]
                      (let [before (net/network-cell-strongest network out)]
                        (when (not= request (connected/payload before))
                          [(message out (collection/content
                                         (publication/next-source-datum out before request :active)))]))))))}))

(defn- record-reply []
  (op/propagator-operator
   {:name 'chat:record
    :input-selector (fn [[reply _target] _ _] [reply])
    :output-selector (fn [[_reply target] _] target)
    :activate
    (fn [network [reply] [target] _]
      (let [result (connected/freeze network (net/network-cell-strongest network reply))
            id (:request-id result)
            before (net/network-cell-strongest network target)
            archive (connected/freeze network before)]
        (when (and (string? id) (map? archive) (not (contains? archive id)))
          (let [complete? (and (= :reply (:kind result)) (= "stop" (:finish-reason result))
                               (false? (:truncated? result)) (string? (:text result)))
                item (if complete? {:text (:text result)}
                         {:error (or (:error result) (str "Incomplete model reply (" (:finish-reason result) ")"))})]
            [(message target (collection/content
                              (publication/next-source-datum target before (assoc archive id item) :active)))]))))}))

(defn- transcript [inbox replies]
  (loop [tail inbox entries [] waiting? false]
    (if-let [{:keys [id payload]} (:car tail)]
      (let [{:keys [text error] :as reply} (get replies id)]
        (recur (:cdr tail)
               (cond-> (conj entries {:label "You" :text payload})
                 reply (conj {:label (if error "Error" "Assistant") :text (or error text)}))
               (or waiting? (nil? reply))))
      {:entries entries :pending waiting?})))

(defn primitive-bindings []
  [['chat:export (connected/export-operator)]
   ['chat:initialize (data/initialize-operator)]
   ['chat:ref (data/reference-operator)]
   ['chat:empty (connected/primitive 'chat:empty (constantly {}))]
   ['chat:initial-state (connected/primitive 'chat:initial-state (constantly {:version 0}))]
   ['chat:feedback (connected/connector :feedback)]
   ['chat:previous-version (connected/primitive 'chat:previous-version #(dec (:version (data/unpack %))))]
   ['chat:transcript (data/observation-operator
                      'chat:transcript
                      (fn [_ [inbox replies]] (transcript inbox replies))
                      identity (fn [_ _ _] []) false)]
   ['chat:io (connected/primitive 'chat:io
                                 (fn [id label view]
                                   (assoc (data/unpack view) :inputId (data/unpack id) :label (data/unpack label))))]
   ['chat:next (select-request)]
   ['chat:record (record-reply)]])
