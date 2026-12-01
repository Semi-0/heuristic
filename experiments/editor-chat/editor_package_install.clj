(ns lain-harness.editor-package-install
  (:require [clojure.edn :as edn]
            [lain-harness.connected-data :as data]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.network :as net]))

(def installer
  (reify ops/EffectInterpreter
    (interpret-effect! [_ owner context {:keys [target names]} emit!]
      (let [job (future
                  (try
                    (let [current (host/current-session owner)
                          aliases (mapv (fn [sym] [sym (env/cell-binding (session/binding-cell current sym))]) names)
                          ext (session/session-extension
                               {:id [:install-editor-bindings (:id target) names]
                                :target (:id target) :frames (:frames target) :primitives aliases})]
                      (emit! (select-keys @(host/submit-extension! owner ext) [:status :message])))
                    (catch Exception e (emit! {:status :error :message (ex-message e)}))
                    (finally ((:complete! context)))))]
        (fn [] (future-cancel job) {:status :closed})))))

(defn primitive-bindings []
  [['upgrade:install
    (ops/async-op installer
      (fn [activate] (activate (fn [target names]
        (let [names (edn/read-string (data/unpack names))]
          (when-not (and (vector? names) (every? symbol? names))
            (throw (ex-info "Expected a vector of binding names" {})))
          (ops/effect-output {:target (data/unpack target) :names names}))))))]
   ['upgrade:result
    (data/observation-once-operator 'upgrade:result
      (fn [network [receipt]]
        (if-let [ref (:source-result-reference (peek (:accepted-forms receipt)))]
          (binding [*print-length* 90 *print-level* 5]
            (pr-str (data/unpack (net/network-cell-strongest network ref))))
          (str (:status receipt))))
      (fn [_ _ _] []))]])
