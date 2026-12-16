(ns lain-harness.identity-receipt
  (:require [lain-harness.connected-data :as data]
            [propagators.cells.value :as value]
            [propagators.compiler-2.runtime.boundary.effects :as effects]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.network :as net]))

(defn- receipt-cells [network report]
  (let [created (set (mapcat :new-effects (:accepted-forms report)))]
    (for [r (effects/outbox-effects network)
          :let [id (:boundary/id r)]
          :when (and (created id) (= 'identity:save (nth id 2 nil))
                     (ops/callback-request? r) (ops/eligible? network r))]
      (:boundary/receipt-id r))))

(defn primitive-bindings []
  [['identity:review
    (data/observation-once-operator 'identity:review
      (fn [_ [events through]]
        (if (pos-int? through) (filterv #(<= (:seq %) through) events) []))
      (fn [_ _ _] []))]
   ['identity:settled
    (data/observation-operator 'identity:settled
      (fn [n [report]]
        (if (some #(value/nothing? (data/unpack (net/network-cell-strongest n %))) (receipt-cells n report))
          connected/pending report))
      identity (fn [n _ [report]] (receipt-cells n report)) true)]])
