(ns lain-harness.journal-pages
  (:require [lain-harness.connected-data :as data]
            [lain-harness.journal-store :as store]))
(defn- page [sym f]
  [sym (data/observation-once-operator
        sym (fn [_ args] {:document-page (apply f (store/root) args)})
        (fn [_ _ _] []))])
(defn primitive-bindings []
  [(page 'archive:list-runs store/runs)
   (page 'archive:list-events store/events)
   (page 'archive:read-event store/event)])
