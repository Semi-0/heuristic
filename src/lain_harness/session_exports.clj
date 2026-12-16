(ns lain-harness.session-exports
  (:require [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]))

(defn install!
  "Alias host-selected bindings into an existing session's lexical child."
  [owner target names]
  (let [current (host/current-session owner)
        aliases (mapv (fn [sym] [sym (env/cell-binding (session/binding-cell current sym))]) names)]
    @(host/submit-extension! owner
       (session/session-extension
        {:id [:install-editor-bindings (:id target) names]
         :target (:id target) :frames (:frames target) :primitives aliases}))))
