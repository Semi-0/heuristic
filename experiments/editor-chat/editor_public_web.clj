(ns lain-harness.editor-public-web
  (:require [cheshire.core :as json]
            [clojure.java.shell :as shell]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]))

(def reader-effect
  (reify ops/EffectInterpreter
    (interpret-effect! [_ _ context url emit!]
      (let [job (future
                  (try
                    (let [{:keys [exit out]} (shell/sh "/usr/bin/python3" "-I" "lain_harness/public_web.py" url)
                          page (if (zero? exit) (json/parse-string out true) {:error "Reader process failed"})]
                      (when-not ((:cancelled? context))
                        (emit! {:document-page {:public-web page}})))
                    (catch Exception e
                      (when-not ((:cancelled? context))
                        (emit! {:document-page {:public-web {:error (ex-message e)}}})))
                    (finally ((:complete! context)))))]
        (fn [] (future-cancel job) {:status :closed})))))

(defn primitive-bindings []
  ;; Older resident editor JVMs have already loaded the receipt classifier.
  ;; Classifying a callback does not install its binding in any other session.
  (when-let [classifier (ns-resolve 'lain-harness.editor-turns 'workspace-tools)]
    (alter-var-root classifier assoc 'web:fetch :web-fetch))
  [['web:fetch (ops/async-op reader-effect
                (fn [make] (make (fn [url] (ops/effect-output (connected/payload url))))))]])
