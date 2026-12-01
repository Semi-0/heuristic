(ns lain-harness.conversation-journal
  "Immutable events shared by the textbox and isolated Soul sessions."
  (:require [clojure.string :as str]
            [propagators.cells.cell :as cells]
            [propagators.datastructures.layered-value :as datum]
            [propagators.ids :as ids]
            [propagators.network :as net])
  (:import [java.nio.charset StandardCharsets]
           [java.time Instant]
           [java.util UUID]))

(def speakers
  {:semi {:name "Semi" :aliases ["Lin"]}
   :codex {:name "Codex" :aliases []}
   :fixture {:name "Fixture" :aliases []}
   :lain {:name "Lain" :aliases []}
   :cli {:name "CLI" :aliases []}
   :datomic {:name "Datomic" :aliases []}
   :environment {:name "Environment" :aliases []}
   :unknown {:name "Unknown" :aliases []}})

(defn speaker-label [speaker]
  (get-in speakers [speaker :name] "Unknown"))

(defn evidence [network cell]
  (let [v (net/network-cell-strongest network cell)
        cell-name (cells/cell-name (net/network-env-lookup network cell))]
    (cond-> {:cell (str (ids/unwrap-node-id cell))
     :premises (->> (into (datum/support-of v) (datum/membership-of v))
                    (map (fn [{:keys [source timestamp premises-status]}]
                           {:source (str (or (ids/unwrap-node-id source) source))
                            :revision timestamp :status premises-status}))
                    (sort-by (juxt :source :revision))
                    vec)}
      (not (cells/anonymous-name? cell-name)) (assoc :cell-name (str cell-name)))))

(defn event-id [run channel kind message-id]
  (keyword "journal"
           (str "e" (str/replace
                      (str (UUID/nameUUIDFromBytes
                            (.getBytes (pr-str [(str run) channel kind message-id])
                                       StandardCharsets/UTF_8))) "-" ""))))

(defn append
  "Return the original journal on replay. Callers commit new events in order."
  [events run {:keys [channel kind message-id depends-on] :as fields}]
  (let [id (event-id run channel kind message-id)
        payload (-> fields
                    (dissoc :evidence)
                    (assoc :id id :run (str run) :depends-on (vec depends-on)))]
    (if-let [old (some #(when (= id (:id %)) %) events)]
      (do
        (when-not (= payload (dissoc old :seq :observed-at :evidence))
          (throw (ex-info "Conflicting event replay" {:id id})))
        events)
      (do
        (when-not (every? (into #{} (map :id) events) depends-on)
          (throw (ex-info "Dependency must precede the event" {:id id :depends-on depends-on})))
        (conj events (assoc payload :seq (inc (count events))
                            :observed-at (str (Instant/now)) :evidence (:evidence fields)))))))

(def request-kind? #{:user :network-result})

(defn request-event? [event] (request-kind? (:kind event)))

(defn user-event [channel message-id text evidence]
  (when-not (and (#{:semi :codex :fixture} channel) (some? message-id) (string? text))
    (throw (ex-info "Expected an ingress channel, client message ID and exact text" {})))
  {:channel channel :speaker channel :kind :user :message-id message-id :text text :evidence evidence})

(defn index [events]
  (mapv #(select-keys % [:id :kind :speaker :seq :depends-on]) events))

(defn record-message [{:keys [kind speaker text id depends-on]}]
  {:role "user"
   :content (str (when (= :tool-call kind) "Journal record: ")
                 (speaker-label speaker) " " (name kind) " " id
                 (when (seq depends-on) (str " depends on " (pr-str depends-on)))
                 "\n" text)})

(defn provider-message [{:keys [kind text] :as event}]
  (case kind
    :environment {:role "system" :content text}
    :assistant {:role "assistant" :content text}
    (record-message event)))
