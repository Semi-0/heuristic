(ns lain-harness.editor-model-io
  "Configure the existing model worker for interactive source generation on GX10."
  (:require [lain-harness.model-io :as model]))

(def sampling
  {:max-tokens 12288 :timeout-ms 480000 :enable-thinking true
   :reasoning-effort "medium" :thinking-token-budget 2048})

(defn primitive-bindings []
  (model/primitive-bindings sampling))
