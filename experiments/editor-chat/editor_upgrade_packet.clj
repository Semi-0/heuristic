(ns lain-harness.editor-upgrade-packet
  (:require [propagators.compiler-2.session.connected :as connected]))
(defn primitive-bindings []
  [['upgrade:describe
    (connected/primitive 'upgrade:describe
      (fn [packet]
        (let [p (connected/payload packet)]
          (if (seq (:messages p))
            (update-in p [:messages 0 :content] str
              "\nEditor extension installed. (bindings) lists the expanded execution tools. (inspect:neighbors (inspect:chronology) 0) reads one hop; pass a returned UUID string to continue. (world:inspect \"w0\") reads the dispatch policy. world:spawn, world:neighbors, world:forget and world:use take a world ID. (world:run \"w0\" false true) tests it. world:rewrite takes a world ID and a (network [feedback timed-check] BODY) returning direct or archive as strings. (world:closure runtime) and (world:timings) inspect code and timing.")
            p))))]])
