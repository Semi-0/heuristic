(ns lain-harness.session-mailbox
  (:require [lain-harness.connected-data :as data]
            [propagators.compiler-2.session.connected :as connected]))

(defn bindings [prefix]
  (let [op #(symbol (str prefix ":" %))]
    [[(op "initialize") (data/initialize-operator)]
     [(op "ref") (data/reference-operator)]
     [(op "initial-state") (connected/primitive (op "initial-state") (constantly {:version 0}))]
     [(op "feedback") (connected/connector :feedback)]
     [(op "previous-version") (connected/primitive (op "previous-version") #(dec (:version (data/unpack %))))]]))

(defn primitive-bindings []
  (bindings "session"))
