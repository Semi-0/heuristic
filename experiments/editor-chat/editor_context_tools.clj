(ns lain-harness.editor-context-tools
  (:require [lain-harness.editor-chat-history :as history]
            [propagators.compiler-2.session.connected :as connected]))

;; The last form of a response requests a page. Its committed journal event
;; wakes the same worker, which services the operation against that turn's DB.
(defn primitive-bindings []
  (into (history/primitive-bindings) (map (fn [[sym op]]
          [sym (connected/primitive sym
                 (fn [& args]
                   {:document-page {:context-operation op :args (mapv connected/payload args)}}))]))
        [['context:index :index] ['context:query :query]]))
