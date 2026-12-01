(ns lain-harness.editor-time
  "Sample the host clock when the compiler evaluates a clock expression."
  (:require [propagators.compiler-2.session.connected :as connected])
  (:import [java.time Instant]))

(defn primitive-bindings []
  [['clock:now (connected/primitive 'clock:now #(str (Instant/now)))]])
