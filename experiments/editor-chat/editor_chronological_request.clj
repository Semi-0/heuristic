(ns lain-harness.editor-chronological-request
  (:require [clojure.edn :as edn]
            [clojure.string :as str]
            [lain-harness.editor-dependency-worker :as database]
            [propagators.compiler-2.session.connected :as connected]))

(defn- database-receipt? [{:keys [kind text]}]
  (and (= :document-page kind)
       (string? text)
       (try (contains? #{:index :query} (:context-operation (edn/read-string text)))
            (catch RuntimeException _ false))))

(defn prepare [candidate events]
  (let [[origin continuation] (some-> (get-in candidate [:packet :id]) (str/split #"/update/" 2))
        receipt (when continuation
                  (last (filter #(= origin (str (:origin %))) events)))]
    (if (database-receipt? receipt)
      (database/prepare candidate events)
      candidate)))

(defn primitive-bindings []
  [['editor:chronological-request
    (connected/primitive 'editor:chronological-request
      (fn [candidate events] (prepare (connected/payload candidate) (connected/payload events))))]])
