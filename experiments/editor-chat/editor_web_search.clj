(ns lain-harness.editor-web-search
  (:require [cheshire.core :as json]
            [clojure.java.shell :as shell]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]))

(def search-effect
  (reify ops/EffectInterpreter
    (interpret-effect! [_ _ context query emit!]
      (let [job (future
                  (try
                    (let [{:keys [exit out]} (shell/sh "/usr/bin/python3" "-I" "lain_harness/public_web.py" "--search" query)
                          page (if (zero? exit) (json/parse-string out true) {:error "Search process failed"})]
                      (when-not ((:cancelled? context))
                        (emit! {:document-page {:web-search page}})))
                    (catch Exception e
                      (when-not ((:cancelled? context))
                        (emit! {:document-page {:web-search {:error (ex-message e)}}})))
                    (finally ((:complete! context)))))]
        (fn [] (future-cancel job) {:status :closed})))))

(defn primitive-bindings []
  (when-let [classifier (ns-resolve 'lain-harness.editor-turns 'workspace-tools)]
    (alter-var-root classifier assoc 'web:search :web-search))
  [['web:search (ops/async-op search-effect
                 (fn [make] (make (fn [query] (ops/effect-output (connected/payload query))))))]])
