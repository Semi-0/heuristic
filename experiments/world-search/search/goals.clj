(ns search.goals
  "Read the pending upstream slice of an ordinary goal cell."
  (:require [propagators.compiler-2.runtime.operators.network-observation :as topology]
            [world.primitives :as world]))

(defn unresolved [{:keys [world]} {:keys [cell producers]}]
  (let [snapshot (topology/frozen-snapshot (world/network world))
        target (world/cell-id world cell)
        ports (set (map #(world/cell-id world (:cell %)) producers))]
    (when (not= (count ports) (count producers))
      (throw (ex-info "Declare each producer port once" {})))
    (loop [todo [target] seen #{} open #{}]
      (if-let [node (peek todo)]
        (if (contains? seen node)
          (recur (pop todo) seen open)
          (let [input? (= :cell (:node/kind (topology/snapshot-node-info snapshot node)))
                observation (when input? (world/observe world node))
                pending? (or (not input?) (= :pending (:status observation)))
                port? (and pending? (:open? observation) (ports node))]
            (recur (if (and pending? (not port?))
                     (into (pop todo) (:node/inputs (topology/snapshot-neighbors snapshot node)))
                     (pop todo))
                   (conj seen node) (cond-> open port? (conj node)))))
        (filterv #(open (world/cell-id world (:cell %))) producers)))))
