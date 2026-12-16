(ns lain-harness.journal-writer
  (:require [lain-harness.connected-data :as data]
            [lain-harness.journal-store :as store]
            [propagators.compiler-2.session.operators :as ops]))

(defn primitive-bindings []
  [['archive:commit
    (ops/async-op
     (reify ops/EffectInterpreter
       (interpret-effect! [_ _ context journal emit!]
         ;; The boundary already runs this effect after commit. Finish the
         ;; atomic writes before acknowledging and leave no worker to cancel.
         (try (emit! (store/retain! (store/root) journal))
              (catch Exception e (emit! {:error (ex-message e)}))
              (finally ((:complete! context))))
         nil))
     (fn [activate] (activate (fn [journal] (ops/effect-output (data/unpack journal))))))]])
