(ns lain-harness.editor-stream-history
  (:require [lain-harness.connected-data :as data]))

(defn primitive-bindings []
  [['editor:live-history
    (data/observation-operator
     'editor:live-history
     (fn [_ [history preview turns]]
       (if (and (= :streaming (:phase preview)) (not (contains? turns (:request-id preview))))
         (cond-> history
           (seq (:thinking preview))
           (update :entries conj {:label "Lain · thinking" :text (:thinking preview)})
           (seq (:text preview))
           (update :entries conj {:label "Lain · writing" :text (:text preview)}))
         history))
     identity (fn [_ _ _] []) false)]])
