(ns demo.step
  (:require [propagators.compiler.model.operator-value :as operator]
            [propagators.infra.message :refer [message]]
            [propagators.infra.network :as net]
            [propagators.runtime.session.extension :as extension]))

(defn bundle []
  (extension/extension-bundle
    {:id :demo/arith
     :effects []
     :bindings [['demo:inc
                 (operator/propagator-operator
                   {:name 'demo:inc
                    :activate (fn [network [in] [out] _]
                                (let [n (net/network-cell-strongest network in)]
                                  (when (number? n)
                                    [(message out (inc n))])))})]]}))
