(ns lain-harness.editor-soul
  (:require [lain-harness.editor-turns :as updates]))

(defn primitive-bindings [] (updates/execution-bindings))
