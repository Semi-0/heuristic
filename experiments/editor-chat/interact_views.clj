(ns lain-harness.interact-views
  (:require [propagators.cells.value :as value]
            [propagators.compiler-2.compiler.basis :as basis]
            [propagators.compiler-2.model.operator-value :as operator]
            [propagators.datastructures.support-collection :as collection]
            [propagators.experimental.ttms-publication :as publication]
            [propagators.experimental.visualization.data :as data]
            [propagators.gur.flat :as gur]
            [propagators.message :as message]
            [propagators.network :as net]))

;; Compose partial snapshots. A waiting child has an empty place in its parent.
(defn- project [name f]
  [name (operator/propagator-operator
         {:name name
          :activate
          (fn [network inputs [out] _]
            (letfn [(sample [_ _ network]
                      (let [args (mapv #(data/payload (net/network-cell-strongest network %)) inputs)
                            result (apply f args)]
                        [(message/message out (collection/content
                          (publication/next-source-datum out (net/network-cell-strongest network out)
                                                         result :active)))]))]
              {:effects [(gur/declare-prop (basis/stable-node-id :view-watch out) name inputs [out] sample)]
               :messages (sample nil nil network)}))})])

(def widget-key :graph.lain-editor.runtime.display/textbox)
(defn- widget [body] {widget-key (merge {:entries [] :pending false} body)})
(def empty-view (widget {:type "empty"}))

(defn- column [& children]
  (let [nodes (mapv #(or (get % widget-key) (get empty-view widget-key)) children)]
    (widget {:type "v-view" :entries (vec (mapcat :entries nodes))
             :pending (boolean (some :pending nodes))
             :children (mapv #(assoc (dissoc % :entries) :rowCount (count (:entries %))) nodes)})))

(defn- progress [& steps]
  (let [steps (partition 2 steps)
        mounts (keep (fn [[label cell]] (when-let [target (:mount cell)] {:label label :target target})) steps)
        waiting (filter (fn [[_ cell]] (value/unusable? cell)) steps)]
    {:value (- (count steps) (count waiting)) :max (count steps)
     :mounts (vec mounts) :label (or (ffirst waiting) "Ready") :loading (boolean (seq waiting))}))

(defn primitive-bindings []
  [(project 'view:progress progress)
   (project 'view:mounted (fn [target] {:mount target}))
   (project 'loading? #(if (seq (:mounts %)) (select-keys % [:loading :mounts]) (true? (:loading %))))
   (project 'progress-bar #(if (and (map? %) (pos? (or (:max %) 0)))
                             (widget (assoc % :type "progress-bar")) empty-view))
   (project 'view:when (fn [condition child]
                         (cond (true? condition) child
                               (map? condition) (update (column child) widget-key assoc
                                                        :type "when-loading" :condition condition)
                               :else empty-view)))
   (project 'textlist #(widget {:type "textlist" :entries (vec (or (:entries %) []))}))
   (project 'interact-text-box #(if (:inputId %) (widget (assoc (select-keys % [:inputId :label :pending])
                                                           :type "interact-text-box")) empty-view))
   (project 'v-view column)])
