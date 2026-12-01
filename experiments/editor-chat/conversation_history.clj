(ns lain-harness.conversation-history
  (:require [lain-harness.editor-turns :as updates]))

(defn primitive-bindings [] (updates/history-bindings))
