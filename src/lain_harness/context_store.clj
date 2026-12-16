(ns lain-harness.context-store
  "Immutable evidence and evidence-backed claims in the existing catalog.
  Functions here are IO adapters; facilities dispatch them only after commit."
  (:require [clojure.edn :as edn]
            [datomic.client.api :as d]
            [lain-harness.catalog :as catalog]
            [lain-harness.context-inspection :as inspection]
            [lain-harness.connected-data :as cd]
            [propagators.compiler-2.runtime.application :as application]
            [propagators.compiler-2.session.host :as host]
            [propagators.network :as net]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.operators :as op]))

(def schema
  (mapv (fn [[ident type many?]]
          {:db/ident ident :db/valueType type
           :db/cardinality (if many? :db.cardinality/many :db.cardinality/one)})
        [[:catalog/evidence-chunk :db.type/string true]
         [:catalog/evidence-kind :db.type/keyword false]
         [:catalog/evidence :db.type/ref true]
         [:catalog/claim-chunk :db.type/string true]
         [:catalog/author :db.type/keyword false]
         [:catalog/result-type :db.type/keyword false]
         [:catalog/result-job :db.type/string false]
         [:catalog/result-request :db.type/ref false]
         [:catalog/exit-code :db.type/long false]
         [:catalog/event-speaker :db.type/keyword false]
         [:catalog/event-seq :db.type/long false]
         [:catalog/event-dependency :db.type/ref true]
         [:catalog/supersedes :db.type/ref true]]))

(defn install! [store]
  (d/transact (:connection store) {:tx-data schema})
  store)

(defn restore [chunks] (apply str (map #(subs % 9) (sort chunks))))
(defn entity [store id]
  (d/pull (d/db (:connection store)) '[*] [:catalog/id id]))

(defn archive! [store id kind text]
  (when-not (and (keyword? id) (keyword? kind) (string? text))
    (throw (ex-info "Evidence requires keyword id/kind and exact text" {})))
  (locking (:references store)
    (let [old (entity store id)
          chunks (catalog/archive-chunks text)]
      (if (:catalog/id old)
        (when-not (and (= kind (:catalog/evidence-kind old))
                      (= (set chunks) (set (:catalog/evidence-chunk old))))
          (throw (ex-info "Immutable evidence identity conflicts" {:id id})))
        (d/transact (:connection store)
                    {:tx-data [{:catalog/id id :catalog/evidence-kind kind
                                :catalog/author :observation
                                :catalog/evidence-chunk chunks}]}))))
  (let [receipt {:status :archived :id id :kind kind}]
    (swap! (:journal store) conj (assoc receipt :operation :archive))
    receipt))

(defn- result-fields [store event]
  (when-let [{:keys [type job request exit stdout stderr]} (:result event)]
    (when-not (and (= [:cli :cli :tool-output] ((juxt :channel :speaker :kind) event))
                   (= type :cli/process) (string? job) (keyword? request)
                   (integer? exit) (string? stderr) (string? stdout) (= stdout (:text event)))
      (throw (ex-info "Invalid CLI result envelope" {:id (:id event)})))
    (let [call (entity store (first (:depends-on event)))
          origin (entity store request)]
      (when-not (and (= 1 (count (:depends-on event))) (= :tool-call (:catalog/evidence-kind call))
                     (= :user (:catalog/evidence-kind origin))
                     (some #{(:db/id origin)} (map :db/id (:catalog/event-dependency call))))
        (throw (ex-info "CLI request does not match its call provenance" {:id (:id event)}))))
    {:catalog/result-type type :catalog/result-job job :catalog/exit-code exit
     :catalog/result-request [:catalog/id request]}))

(defn archive-event! [store {:keys [id kind speaker seq depends-on] :as event}]
  (let [chunks (catalog/archive-chunks (pr-str event))]
    (locking (:references store)
      (let [old (entity store id)]
        (if (:catalog/id old)
          (when-not (and (= kind (:catalog/evidence-kind old))
                         (= (set chunks) (set (:catalog/evidence-chunk old))))
            (throw (ex-info "Immutable journal event conflicts" {:id id})))
          (d/transact (:connection store)
                      {:tx-data [(cond-> (merge (result-fields store event) {:catalog/id id :catalog/evidence-kind kind
                                         :catalog/author :observation :catalog/evidence-chunk chunks
                                         :catalog/event-speaker speaker :catalog/event-seq seq})
                                  (clojure.core/seq depends-on)
                                  (assoc :catalog/event-dependency
                                         (mapv #(vector :catalog/id %) depends-on)))]}))))
    (let [receipt {:operation :archive-event :id id :kind kind :speaker speaker :seq seq}]
      (swap! (:journal store) conj receipt)
      receipt)))

(defn store-result!
  "Store a typed agent result with an immutable ID and a reference to its evidence."
  [store id type job evidence-id value]
  (when-not (and (keyword? id) (keyword? type) (string? job) (keyword? evidence-id)
                 (string? value))
    (throw (ex-info "Expected result ID, type, job, evidence ID and exact value text" {})))
  (let [record {:type type :job job :evidence evidence-id :value value}
        chunks (catalog/archive-chunks (pr-str record))]
    (locking (:references store)
      (when-not (:catalog/evidence-kind (entity store evidence-id))
        (throw (ex-info "Unknown result evidence" {:id evidence-id})))
      (let [old (entity store id)]
        (if (:catalog/id old)
          (when-not (and (= :agent (:catalog/author old)) (= :agent-result (:catalog/evidence-kind old))
                         (= (set chunks) (set (:catalog/evidence-chunk old))))
            (throw (ex-info "Immutable result identity conflicts" {:id id})))
          (d/transact (:connection store)
                      {:tx-data [{:catalog/id id :catalog/author :agent
                                  :catalog/evidence-kind :agent-result :catalog/result-type type
                                  :catalog/result-job job :catalog/evidence [[:catalog/id evidence-id]]
                                  :catalog/evidence-chunk chunks}]}))))
    {:status :stored :id id :evidence evidence-id}))

(defn read! [store id offset limit]
  (when-not (and (nat-int? offset) (pos-int? limit) (<= limit 2048))
    (throw (ex-info "Read requires codepoint offset and limit 1..2048" {})))
  (let [record (entity store id)]
    (when-not (:catalog/evidence-kind record)
      (throw (ex-info "Missing evidence" {:id id})))
    (let [text (restore (:catalog/evidence-chunk record))
          points (.toArray (.codePoints ^String text))
          n (alength points) end (min n (+ offset limit))]
      (when (> offset n) (throw (ex-info "Offset beyond evidence" {:id id})))
      (let [result {:id id :kind (:catalog/evidence-kind record) :offset offset
                    :text (String. points offset (- end offset))
                    :next (when (< end n) end) :complete? (= end n) :codepoints n}]
        (swap! (:journal store) conj {:operation :read :result result})
        result))))

(def claim-keys
  #{:catalog/id :catalog/description :catalog/interface :catalog/assumptions
    :catalog/example :catalog/status :catalog/tag :catalog/capability
    :catalog/depends-on :catalog/evidence :catalog/supersedes})

(defn index! [store text]
  (let [record (edn/read-string text) id (:catalog/id record)
        evidence (:catalog/evidence record)]
    (when-not (and (map? record) (keyword? id)
                   (every? claim-keys (keys record))
                   (string? (:catalog/description record)) (seq evidence))
      (throw (ex-info "Index requires description and supporting evidence references" {})))
    (locking (:references store)
      (doseq [[attribute refs] (select-keys record [:catalog/evidence :catalog/capability :catalog/depends-on :catalog/supersedes])
              ref refs]
        (when-not (and (vector? ref) (= 2 (count ref)) (= :catalog/id (first ref))
                       (keyword? (second ref))
                       (if (= attribute :catalog/evidence)
                         (:catalog/evidence-kind (entity store (second ref)))
                         (:catalog/id (entity store (second ref)))))
          (throw (ex-info "Invalid index reference" {:attribute attribute :reference ref}))))
      (let [old (entity store id)
            registered (when (:catalog/registration old)
                         (edn/read-string (:catalog/registration old)))
            chunks (catalog/archive-chunks (pr-str record))]
        (when (and (:catalog/id old) (not (:catalog/claim-chunk old)) (nil? registered))
          (throw (ex-info "Claim identity already belongs to another record" {:id id})))
        (if (:catalog/claim-chunk old)
          (when-not (= record (edn/read-string (restore (:catalog/claim-chunk old))))
            (throw (ex-info "Immutable claim identity conflicts; create a version" {:id id})))
          (do
            ;; An existing callable registration may be annotated, never rewritten.
            (doseq [[k v] (dissoc record :catalog/evidence)]
              (when (and (contains? registered k) (not= v (get registered k)))
                (throw (ex-info "Index conflicts with existing metadata" {:id id :attribute k}))))
            (d/transact (:connection store)
                        {:tx-data [(assoc record :catalog/author :agent
                                          :catalog/claim-chunk chunks)]})))))
    (swap! (:journal store) conj {:operation :index :id id :claim record})
    {:status :indexed :id id :certified? false}))

(defn page! [store query-text rules-text cursor limit]
  (when-not (and (pos-int? limit) (<= limit 32))
    (throw (ex-info "Page limit must be 1..32" {})))
  (let [query (edn/read-string query-text) rules (edn/read-string rules-text)
        _ (catalog/validate-query query rules)
        _ (when (some #{:catalog/evidence-chunk :catalog/claim-chunk
                        :catalog/source-chunk :catalog/admission-chunk :catalog/registration}
                      (tree-seq coll? seq [query rules]))
            (throw (ex-info "Use chunked evidence reads for archived content" {})))
        current (d/db (:connection store))
        _ (when (and cursor (not (and (= query (:query cursor)) (= rules (:rules cursor))
                                      (nat-int? (:offset cursor)) (integer? (:basis cursor))
                                      (<= (:basis cursor) (:t current)))))
            (throw (ex-info "Cursor does not match query" {})))
        basis (or (:basis cursor) (:t current))
        database (if cursor (d/as-of current (:basis cursor)) current)
        offset (or (:offset cursor) 0)
        rows (vec (sort-by pr-str (d/q {:query query :args [database rules]})))
        end (min (count rows) (+ offset limit))]
    (when (> offset (count rows)) (throw (ex-info "Invalid page offset" {})))
    (let [result {:rows (subvec rows offset end) :basis basis
                  :next (when (< end (count rows))
                          {:query query :rules rules :basis basis :offset end})
                  :complete? (= end (count rows)) :absence-established? false}]
      (swap! (:journal store) conj {:operation :page :query query :rules rules :result result})
      result)))

(defn lineage! [store id]
  (let [db (d/db (:connection store))
        fields [:catalog/id :catalog/evidence-kind :catalog/event-speaker :catalog/event-seq]
        parents (fn [pattern] (conj fields {(list 'limit :catalog/event-dependency 9) pattern}))
        event (d/pull db (parents (parents fields)) [:catalog/id id])]
    (when-not (:catalog/event-seq event)
      (throw (ex-info "Lineage requires an archived journal event" {:id id})))
    (letfn [(node [e depth]
              (let [deps (:catalog/event-dependency e)]
                (cond-> {:id (:catalog/id e) :kind (:catalog/evidence-kind e)
                         :speaker (:catalog/event-speaker e) :seq (:catalog/event-seq e)}
                  (pos? depth) (assoc :parents (mapv #(node % (dec depth))
                                                     (take 8 (sort-by :catalog/event-seq deps))))
                  (> (count deps) 8) (assoc :truncated? true))))]
      (node event 2))))

(defn facilities [store]
  (let [operations {:archive (partial archive! store) :read (partial read! store)
                    :store-result (partial store-result! store) :lineage (partial lineage! store) :index (partial index! store) :page (partial page! store)
                    :resolve (partial catalog/resolve! store) :register (partial catalog/register! store)}
        interpreter
        (reify op/EffectInterpreter
          (interpret-effect! [_ owner context {:keys [operation arguments]} emit!]
            (let [result (try
                           (let [network (session/network (host/current-session owner))]
                             (when-let [authorize (:authorize store)]
                               (authorize operation arguments))
                             (case operation
                               :inspect (apply inspection/inspect network arguments)
                               :register (let [reference (second arguments)
                                               v (when (contains? (net/net-graph network) reference)
                                                   (cd/unpack (net/network-cell-strongest network reference)))]
                                           (when-not (and (map? v) (get v application/compiler-callable-key))
                                             (throw (ex-info "Registration requires a live callable reference" {})))
                                           (apply (get operations :register) arguments))
                               :resolve (let [reference (apply (get operations :resolve) arguments)]
                                          (if (contains? (net/net-graph network) reference)
                                            reference
                                            {:status :missing-live-reference :id (first arguments)}))
                               (apply (get operations operation) arguments)))
                              (catch Exception e
                                {:status :error :diagnostic (ex-message e) :details (ex-data e)}))]
              (swap! (:journal store) conj {:operation :boundary :capability operation
                                           :arguments arguments :result result})
              (when-not (= :accepted (emit! result))
                (throw (ex-info "Context result delivery failed" {:operation operation})))
              ((:complete! context))
              nil)))]
    (session/session-extension
     {:id ::facilities
      :primitives
      (into {} (for [[name operation] {'context:archive :archive 'context:read :read
                                       'context:store-result :store-result 'context:index :index 'context:query :page 'context:lineage :lineage
                                       'context:resolve :resolve 'context:inspect :inspect 'context:register :register}]
                 [name (op/async-op interpreter
                                    (fn [make]
                                      (make (fn [& arguments]
                                              (op/effect-output {:operation operation :arguments arguments})))))]))})))
