(ns lain-harness.editor-model-io
  "Configure the existing model worker for interactive source generation on GX10."
  (:require [lain-harness.model-io :as model]))

(def sampling
  {:max-tokens 12288 :timeout-ms 7200000 :temperature 1.0 :enable-thinking true
   :reasoning-effort "xhigh" :thinking-token-budget 2048})

(defn primitive-bindings []
  (model/primitive-bindings sampling))
