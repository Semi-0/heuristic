(ns lain-harness.binding-struct
  "Bulk lexical exports. Capture cells without forcing their values, and install
  the complete ordered schema in one frame."
  (:require [propagators.compiler-2.compiler.basis :as basis]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.model.operator-value :as operator]
            [propagators.compiler-2.session.connected :as connected]))

(defrecord BindingStruct [fields])

(defn- constructor []
  ;; A binding struct has an ordered, complete schema even when its endpoint
  ;; cells are unknown. Only field names participate in readiness.
  (operator/propagator-operator
   {:name 'env:struct
    :activate
    (fn [network arguments [output] context]
      (when (odd? (count arguments))
        (throw (ex-info "env:struct expects keyword/endpoint pairs" {:arity (count arguments)})))
      (let [fields (partition 2 arguments)
            endpoints (mapv second fields)
            construct (fn [& names]
                        (when-not (every? keyword? names)
                          (throw (ex-info "env:struct field names must be keywords" {:fields names})))
                        (when-not (= (count names) (count (distinct names)))
                          (throw (ex-info "env:struct field names must be unique" {:fields names})))
                        (->BindingStruct (mapv #(vector (symbol %1) (env/cell-binding %2)) names endpoints)))]
        ((operator/operator-activate (connected/primitive 'env:struct construct))
         network context (mapv first fields) output)))}))

(defn extend-frame [child parent fields inputs output]
  (when-not (instance? BindingStruct fields)
    (throw (ex-info "Expected a binding struct constructed with env:struct" {})))
  (if (empty? (:fields fields))
    parent
    (child parent (basis/stable-node-id :harness-binding-struct inputs output)
           (:fields fields))))

(defn primitive-bindings []
  ;; Resolve the loaded environment here so the editor can add this module to
  ;; an existing process and use that process's own lexical environment records.
  (let [child (requiring-resolve 'lain-harness.environment/child)]
    [['env:struct (constructor)]
     ['env:extend
      (operator/propagator-operator
       {:name 'env:extend
        :activate
        (fn [network inputs [output] context]
          ((operator/operator-activate
            (connected/primitive 'env:extend
                                 (fn [parent fields] (extend-frame child parent fields inputs output))))
           network context inputs output))})]]))
