(ns observatory.scene
  "Bounded renderer-neutral projection. Never serialize runtime identities or values."
  (:require [graph.vijual.layout.nodes :as layout]
            [propagators.compiler-2.runtime.application :as application]
            [propagators.compiler-2.runtime.operators.network-observation :as topology]
            [propagators.gur :as gur]
            [propagators.network :as net]
            [propagators.relationship :as rel]
            [propagators.relationship-dataflow :as dataflow]
            [propagators.relationship-observer :as relationships]
            [propagators.semantic-trace.capture :as capture]
            [propagators.semantic-trace.facts :as facts]
            [world.primitives :as w]))

(defn- upstream [nodes edges root]
  (let [inputs (group-by second edges)
        index (into {} (map (juxt :id identity) nodes))]
    (loop [todo [root] seen #{} result []]
      (if (or (empty? todo) (>= (count result) 48))
        result
        (let [id (first todo)]
          (if (or (seen id) (nil? (index id)))
            (recur (rest todo) seen result)
            (recur (concat (rest todo) (map first (inputs id)))
                   (conj seen id) (conj result (index id)))))))))

(defn- topology-view [fragment scope]
  ;; Select topology directly from the shared tracer. Even the intermediate
  ;; view has no cell values, diagnostics or editor runtime dependencies.
  (let [{:keys [nodes edges node-kinds] :as graph} (capture/scope fragment scope)]
    {:nodes (mapv (fn [[id label]]
                    {:id id :label label :kind (get node-kinds id :cell)
                     :nested-scope (get (:semantic-capture/nested-scopes graph) id)})
                  (sort-by (comp pr-str key) nodes))
     :edges edges}))

(defn- project [{:keys [nodes edges]} root]
  (let [target (when root (some #(when (= root (last (:id %))) (:id %)) nodes))
        chosen (if target (upstream nodes edges target) (vec (take 48 nodes)))
        ids (zipmap (map :id chosen) (range))
        links (vec (for [[a b] edges :when (and (ids a) (ids b))] [(ids a) (ids b)]))
        boxes (mapv (fn [{:keys [id label kind]}]
                      (let [i (ids id)]
                        {:id i :kind kind
                         :label (if (or (string? label) (symbol? label) (keyword? label) (number? label))
                                  (let [s (str label)]
                                    (if (.startsWith s "compiler-2.implicit-return/") "return"
                                        (apply str (take 42 s))))
                                  (name kind))
                         :position [(* 155 (mod i 5)) (+ (* 85 (quot i 5)) (* 30 (mod i 2)))]
                         :size [130 46]})) chosen)]
    {:nodes (mapv #(update % :position (fn [xy] (mapv (comp long double) xy)))
                  (layout/layout-nodes boxes links {:iterations 20}))
     :edges links :omitted (- (count nodes) (count chosen))}))

(defn- nested-under [relations starts]
  (loop [todo (vec (mapcat #(rel/children relations %) starts)) seen #{}]
    (if-let [id (peek todo)]
      (if (contains? seen id)
        (recur (pop todo) seen)
        (recur (into (pop todo) (rel/children relations id)) (conj seen id)))
      seen)))

(defn- outer-view [network]
  ;; For an outer projection, a declaration strictly below a retained
  ;; application can never be a root. Keep the entire ownership relation:
  ;; even a copy inside an omitted body still has its enclosing ancestor.
  ;; Leave cycles with no such ancestor to the ordinary semantic rules.
  (let [relations (net/net-relationship network)
        apps (facts/applications network [:outer])
        ids (mapv :id apps)
        owned (nested-under relations ids)
        hidden (nested-under relations (remove owned ids))
        omitted (into #{} (comp (filter #(hidden (:id %))) (map :application-id)) apps)]
    (if (empty? omitted)
      network
      (net/update-net-dict-entry
       network gur/name-bindings-key update application/application-name-scope
       (fn [declarations]
         (into {} (remove (fn [[k _]] (and (vector? k) (omitted (first k))))) declarations))))))

(defn- root-fragment [snapshot network id]
  ;; The renderer needs a single outer scope. Seed the semantic projection
  ;; directly at the observed port. Asking for all connected root keys first
  ;; would classify ownership twice on exactly the same network.
  (let [node #(rel/node-key [:outer] %)
        seeds (set (map node (facts/root-seeds network [id])))
        scope (assoc (relationships/snapshot network #{(node id)}) :dataflow/seeds seeds)
        ;; Only the outer graph query sees the narrower declaration index.
        ;; Nested captures and evidence use the original snapshot.
        graph (dataflow/semantic-network-graph (outer-view network) scope)]
    (capture/capture-fragment snapshot {:graph graph})))

(defn capture [world root]
  (let [network (w/network world)
        snapshot (topology/frozen-snapshot network)
        id (w/cell-id world root)
        fragment (root-fragment snapshot network id)
        outer (topology-view fragment :root)
        scope (some :nested-scope (:nodes outer))]
    (cond-> (project outer id)
      (and scope (= root "observed-result"))
      (assoc :inner (project (topology-view
                              (capture/capture-fragment snapshot
                                {:observation (capture/observation-id fragment)
                                 :scope scope :parent (second scope)}) scope) nil)))))
