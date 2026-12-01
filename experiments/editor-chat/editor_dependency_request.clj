(ns lain-harness.editor-dependency-request
  (:require [lain-harness.editor-dependency-worker :as dependencies]))
(defn primitive-bindings [] (dependencies/context-bindings))
