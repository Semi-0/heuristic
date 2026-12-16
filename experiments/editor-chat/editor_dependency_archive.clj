;; Runs in a short-lived JVM with Datomic Local on its classpath. The native
;; editor can keep serving its existing sessions on their original classpath.
(require '[clojure.edn :as edn] '[clojure.java.io :as io] '[datomic.client.api :as d] '[clojure.string :as str])
(def schema
  (mapv (fn [[id type cardinality]]
          (cond-> {:db/ident id :db/valueType type :db/cardinality cardinality}
            (= id :journal/id) (assoc :db/unique :db.unique/identity)))
        [[:journal/id :db.type/string :db.cardinality/one]
         [:journal/payload :db.type/string :db.cardinality/many]
         [:journal/parents :db.type/ref :db.cardinality/many]
         [:journal/selected :db.type/ref :db.cardinality/many]
         [:claim/source :db.type/ref :db.cardinality/one]
         [:claim/target :db.type/ref :db.cardinality/one]
         [:claim/relation :db.type/keyword :db.cardinality/one]
         [:claim/description :db.type/string :db.cardinality/one]
         [:claim/author :db.type/keyword :db.cardinality/one]]))
(defn key-for [id] (str id))
(defn selection-key [id] (str "selection/" id))
(defn encode [x]
  (mapv (fn [i points] (format "%08d:%s" i (String. (int-array points) 0 (count points))))
        (range) (partition-all 512 (.toArray (.codePoints ^String (pr-str x))))))
(defn decode [chunks] (edn/read-string (apply str (map #(subs % 9) (sort chunks)))))
(defn journal-links [db ref by-id]
  (let [id (str (:id ref))
        points (fn [query direction relation]
                 (for [[other] (d/q query db id)
                       :let [other-event (by-id other)]
                       :when other-event]
                   {:direction direction :relation relation :event (:seq other-event) :event-id (:id other-event)}))]
    (concat
     (points '[:find ?oid :in $ ?id :where [?e :journal/id ?id] [?e :journal/parents ?o]
               [?o :journal/id ?oid]] :outgoing :parent)
     (points '[:find ?oid :in $ ?id :where [?e :journal/id ?id] [?o :journal/parents ?e]
               [?o :journal/id ?oid]] :incoming :parent)
     (points '[:find ?oid :in $ ?id :where [?e :journal/id ?id] [?e :journal/selected ?r]
               [?r :journal/selected ?o] [?o :journal/id ?oid]] :outgoing :selected)
     (points '[:find ?oid :in $ ?id :where [?e :journal/id ?id] [?r :journal/selected ?e]
               [?o :journal/selected ?r] [?o :journal/id ?oid]] :incoming :selected))))

(defn context-operation! [conn events {:keys [context-operation args]}]
  (try
    (let [by-seq (into {} (map (juxt :seq identity)) events)
          by-id (into {} (map (juxt (comp str :id) identity)) events)
          event (fn [ref] (or (by-seq ref) (by-id (str ref))))
          [source relation target description] args]
      (case context-operation
        :index
        (let [from (event source) to (event target)]
          (when-not (and (= 4 (count args)) from to (keyword? relation)
                         (string? description) (<= 1 (count description) 512) (not (str/blank? description)))
            (throw (ex-info "Expected visible source event, relation keyword, visible evidence event, and a description of 1..512 characters." {})))
          (let [identity [(str (:id from)) relation (str (:id to)) description]
                id (str "claim/" (java.util.UUID/nameUUIDFromBytes (.getBytes (pr-str identity) "UTF-8")))]
            (d/transact conn {:tx-data [{:journal/id id :claim/source [:journal/id (first identity)]
                                         :claim/target [:journal/id (nth identity 2)] :claim/author :lain
                                         :claim/relation relation :claim/description description}]})
            {:status :indexed :id id :source (:seq from) :relation relation :target (:seq to)}))
        :query
        (let [[key offset] args
              offset (or offset 0)
              ref (event key)]
          (when-not (and (<= 1 (count args) 2) (nat-int? offset)
                         (or ref (and (string? key) (not (str/blank? key))) (keyword? key)))
            (throw (ex-info "Expected description text, relation keyword or visible event number, and optional offset." {})))
          (let [rows (d/q '[:find ?id ?src ?rel ?dst ?desc
                            :where [?c :claim/author :lain] [?c :journal/id ?id]
                            [?c :claim/source ?s] [?s :journal/id ?src] [?c :claim/target ?t]
                            [?t :journal/id ?dst] [?c :claim/relation ?rel] [?c :claim/description ?desc]]
                          (d/db conn))
                matches (for [[id src rel dst desc] rows
                              :let [from (by-id src) to (by-id dst)]
                              :when (and from to
                                         (cond ref (some #{(str (:id ref))} [src dst])
                                               (keyword? key) (= key rel)
                                               :else (str/includes? (str/lower-case desc) (str/lower-case key))))]
                          {:id id :source (:seq from) :relation rel :target (:seq to)
                           :source-id (:id from) :target-id (:id to) :description desc :author :lain})
                links (when ref (sort-by (juxt :direction :relation :event) (journal-links (d/db conn) ref by-id)))
                page (vec (take 9 (drop offset (concat links (sort-by :id matches)))))]
            {:status :ok :claims (filterv :id (take 8 page)) :journal-links (filterv :event (take 8 page)) :next (when (= 9 (count page)) (+ offset 8))}))))
    (catch clojure.lang.ExceptionInfo e {:status :error :message (ex-message e)})))

(defn archive-and-read! [path {:keys [events selected request operation]}]
  (let [client (d/client {:server-type :datomic-local :storage-dir path :system "soul"})
        _ (d/create-database client {:db-name "journal"})
        conn (d/connect client {:db-name "journal"})
        _ (d/transact conn {:tx-data schema})
        before (d/db conn)
        existing (into #{} (map first) (d/q '[:find ?id :where [_ :journal/id ?id]] before))
        visible (into {} (map (juxt (comp key-for :id) identity)) events)
        fresh (remove #(existing (key-for (:id %))) events)
        record (fn [e]
                 (let [id (key-for (:id e)) parents (mapv key-for (:depends-on e))
                       prior (when (= :assistant (:kind e)) (selection-key (:message-id e)))]
                   (cond-> {:db/id id :journal/id id :journal/payload (encode e)}
                     (seq parents) (assoc :journal/parents
                                          (mapv #(if (existing %) [:journal/id %] %) parents))
                     (existing prior) (assoc :journal/selected [[:journal/id prior]]))))
        _ (when (seq fresh) (d/transact conn {:tx-data (mapv record fresh)}))
        keys (mapv key-for selected)
        receipt (selection-key request)
        _ (when (existing receipt)
            (let [old (d/pull before '[{(limit :journal/selected nil) [:journal/id]}] [:journal/id receipt])]
              (when-not (= (set keys) (set (map :journal/id (:journal/selected old))))
                (throw (ex-info "Selection conflicts with saved request" {})))))
        _ (when-not (existing receipt)
            (d/transact conn {:tx-data [(cond-> {:journal/id receipt}
                                          (seq keys) (assoc :journal/selected (mapv #(vector :journal/id %) keys)))]}))
        db (d/db conn)
        lookup (fn [id] (d/pull db '[(limit :journal/payload nil) {(limit :journal/parents nil) [:journal/id]}
                                      {(limit :journal/selected nil) [:journal/id]}] [:journal/id id]))]
    (loop [todo keys seen #{} found []]
      (if-let [id (first todo)]
        (if (seen id) (recur (next todo) seen found)
          (let [e (lookup id) payload (:journal/payload e)
                original (when payload (decode payload))
                allowed (if original (= original (visible id)) (.startsWith ^String id "selection/"))]
            (when-not allowed (throw (ex-info "Reference outside the visible journal snapshot" {})))
            (recur (concat (next todo) (map :journal/id (concat (:journal/parents e) (:journal/selected e))))
                   (conj seen id) (cond-> found original (conj original)))))
        (let [records (vec (sort-by :seq found))]
          (if operation {:events records :context-result (context-operation! conn events operation)} records))))))
(let [[path] *command-line-args*]
  (prn (archive-and-read! path (edn/read-string (slurp *in*))))
  (shutdown-agents))
