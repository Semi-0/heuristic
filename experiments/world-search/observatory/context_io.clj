(ns observatory.context-io
  "Trusted context storage and request validation. No strategy or inference.
   The caller supplies immutable observations, the reader and the wire counter."
  (:require [lain-harness.context-store :as store]))

(defn archive! [db measure {:keys [id kind role text needs readers] :as entry}]
  ;; The serving template requires a user query before an assistant turn.
  ;; This prefix is local to the per-entry estimate. The journal stores
  ;; only the original role and text. request! measures the real conversation.
  (let [message {:role role :content text}
        cost (measure (if (= role :assistant)
                        [{:role :user :content ""} message]
                        [message]))]
    (when-not (and (nat-int? cost) (vector? needs) (every? keyword? needs)
                   (set? readers) (#{:system :user :assistant} role))
      (throw (ex-info "Invalid observation metadata" {:id id})))
    (store/archive! db id kind text)
    (assoc (dissoc entry :text) :tokens cost)))

(defn frame [journal reader {:keys [base limit reserve pins withdrawn] :as envelope}]
  (let [rows (filterv #(contains? (:readers %) reader) journal)]
    (when-not (and (= (count journal) (count (set (map :id journal))))
                   (every? nat-int? [base limit reserve])
                   (vector? pins) (vector? withdrawn))
      (throw (ex-info "Invalid journal or context envelope" {})))
    (assoc envelope :rows (mapv #(dissoc % :readers) rows)
                    :withdrawn (filterv (set (map :id rows)) withdrawn))))

(defn- message! [db {:keys [id role kind]}]
  (loop [offset 0 body (StringBuilder.)]
    (let [page (store/read! db id offset 2048)]
      (when-not (= kind (:kind page))
        (throw (ex-info "Observation kind changed" {:id id})))
      (.append body ^String (:text page))
      (if-let [next (:next page)]
        (recur next body)
        {:role role :content (str body)}))))

(defn supported? [{:keys [pins withdrawn]} chosen]
  (let [ids (set (map :id chosen))]
    (and (not-any? (set withdrawn) ids) (every? ids pins)
         (boolean (reduce (fn [seen {:keys [id needs]}]
                            (if (every? seen needs) (conj seen id) (reduced false)))
                          #{} chosen)))))

(defn request!
  "Use the trusted reader frame, never a copy returned by a strategy.
   Recheck the fully formatted request even if per-message costs were estimates."
  [db measure {:keys [rows reserve limit] :as frame} {:keys [status ids]}]
  (let [chosen (filterv (comp (set ids) :id) rows)]
    (when-not (and (= :ready status) (vector? ids) (= ids (mapv :id chosen))
                   (supported? frame chosen))
      (throw (ex-info "Context is unavailable or unsupported" {})))
    (let [messages (mapv #(message! db %) chosen)
          tokens (measure messages)]
      (when-not (and (nat-int? tokens) (<= (+ reserve tokens) limit))
        (throw (ex-info "Formatted request exceeds budget" {:status :overflow :tokens tokens})))
      {:messages messages :tokens tokens})))
