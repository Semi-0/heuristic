(ns lain-harness.dependency-model
  (:require [lain-harness.blazux :as provider]))

(def settings
  (assoc provider/sampling-defaults :model "qwen3.8-flash-next" :reasoning-effort "xhigh"
         :max-tokens 32768 :timeout-ms 2400000))
