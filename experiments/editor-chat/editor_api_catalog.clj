(ns lain-harness.editor-api-catalog
  (:require [clojure.edn :as edn]
            [clojure.string :as str]
            [lain-harness.connected-data :as data]
            [lain-harness.environment :as environment]
            [lain-harness.editor-dispatch-world :as dispatch]
            [propagators.cells.value :as value]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.model.env.index :as index]
            [propagators.compiler-2.model.closure-value :as closure]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.network :as net]))

(defn scope [network e]
  (let [frames (:frames (net/network-dict-entry network env/lexical-topology-key))
        dynamic (index/runtime-topology network)
        parent #(or (get-in e [:frames % :parent]) (get-in frames [% :parent-id])
                    (get dynamic [:frame % :parent-id]))
        chain (loop [id (:id e) seen []]
                (if (or (nil? id) (some #{id} seen)) seen (recur (parent id) (conj seen id))))
        live (environment/local-bindings-in network (set chain))]
    (reduce (fn [m id]
              (merge m (into {} (for [[sym binding] (get-in e [:frames id :bindings])]
                                  [sym (env/binding-id binding)]))
                     (get live id)))
            {} (reverse chain))))

(defn entry [network cell]
  (let [v (data/unpack (net/network-cell-strongest network cell))
        decl (app/callable-declaration v)]
    {:kind (cond (value/unusable? v) :waiting
                 (closure/closure-info? decl) :network
                 (or (op/operator-closure? v) (op/operator-closure? decl)) :primitive
                 :else :value)
     :value v}))

(defn directory [network e docs]
  (let [cells (scope network e)]
    (into (sorted-map)
          (keep (fn [n] (when-let [cell (cells (symbol n))]
                          [n (:kind (entry network cell))])))
          (keys docs))))

(defn help [network e docs name]
  (if-let [cell (and (string? name) (get (scope network e) (symbol name)))]
    (let [{:keys [kind value]} (entry network cell)]
      (cond-> (assoc (or (get docs name) {:api/name name :documentation :uncatalogued}) :kind kind)
        (and (= kind :network) (not (contains? docs name)))
        (assoc :source (try (pr-str (dispatch/live-source value)) (catch Exception _ :unavailable)))))
    {:error :unknown-binding :name name}))

(defn primitive-bindings []
  (let [{:keys [entries basis]} (edn/read-string (slurp "lain-documents/api/snapshot.edn"))
        observe (fn [sym f]
                  [sym (data/observation-once-operator sym f (fn [_ _ _] []))])
        page (fn [x] {:document-page (assoc x :basis basis)})]
    [(observe 'api:list (fn [n [e]]
                         (let [d (directory n e entries)]
                           (page {:count (count d) :exports d}))))
     (observe 'api:scope (fn [n [e offset]]
                          (if-not (nat-int? offset)
                            (page {:error :expected-nonnegative-offset})
                            (let [items (sort-by (comp str key) (scope n e))
                                  part (take 33 (drop offset items))]
                              (page {:total (count items)
                                     :bindings (mapv (fn [[sym cell]] [(str sym) (:kind (entry n cell))])
                                                     (take 32 part))
                                     :next (when (> (count part) 32) (+ offset 32))})))))
     (observe 'api:help (fn [n [e name]] (page (help n e entries name))))
     (observe 'api:search (fn [n [e term]]
                           (let [d (directory n e entries)]
                             (page {:matches (vec (for [[k _] d
                                                       :when (and (string? term)
                                                                  (str/includes? (str/lower-case (str (get entries k))) (str/lower-case term)))] k))}))))
     (observe 'api:describe-packet
              (fn [n [packet e]]
                (if (seq (:messages packet))
                  (let [d (directory n e entries)
                        note (str "\nCurrent reply environment is api:env. It has " (count d)
                                  " documented exports (operations and values): " (str/join ", " (keys d))
                                  ". For discovery questions execute (api:list api:env). For signatures, descriptions and examples execute (api:help api:env \"world:run\"); for search use (api:search api:env \"neighbor\"). These calls return tool receipts automatically. (api:scope api:env 0) also lists inherited compiler names and local definitions. Use the live inventory when earlier chat described fewer tools.")]
                    (update-in packet [:messages 0 :content] str note))
                  packet)))]))
