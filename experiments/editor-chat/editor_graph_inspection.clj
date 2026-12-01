(ns lain-harness.editor-graph-inspection
  (:require [lain-harness.connected-data :as data]
            [lain-harness.soul-session :as soul]
            [propagators.compiler-2.runtime.operators.network-observation :as observation]
            [propagators.ids :as ids]
            [propagators.network :as net]))

(defn- summarize [snapshot node]
  (let [{:node/keys [kind name]} (observation/snapshot-node-info snapshot node)]
    {:id (str (ids/unwrap-node-id node)) :kind kind :name (str name)}))

(defn- neighbors [network [reference offset]]
  (when-not (nat-int? offset)
    (throw (ex-info "inspect:neighbors expects a node and a nonnegative offset" {})))
  (let [node (if (string? reference) (some-> (parse-uuid reference) ids/->NodeId) reference)]
    (if-not (contains? (net/net-graph network) node)
      {:status :unknown-node}
      (let [snapshot (observation/frozen-snapshot network)
            {:node/keys [inputs outputs]} (observation/snapshot-neighbors snapshot node)
            edges (concat (map vector (repeat :input) inputs) (map vector (repeat :output) outputs))
            total (+ (count inputs) (count outputs))]
        {:node (summarize snapshot node)
         :neighbors (mapv (fn [[direction id]] (assoc (summarize snapshot id) :direction direction))
                          (take 12 (drop offset edges)))
         :total total :next (when (< (+ offset 12) total) (+ offset 12))}))))

(defn primitive-bindings []
  (let [once (fn [name f]
               [name (data/observation-once-operator name f (fn [_ _ _] []))])]
    [(once 'inspect:neighbors neighbors)
     (once 'inspect:bindings
           (fn [network [env]]
             (pr-str (sort (map :name (soul/visible-facts network env))))))]))
