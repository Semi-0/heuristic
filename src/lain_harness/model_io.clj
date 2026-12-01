(ns lain-harness.model-io
  (:require [lain-harness.model-worker :as worker]))

(def interpreter worker/interpreter)
(def request-value worker/request-value)
(def primitive-bindings worker/primitive-bindings)
