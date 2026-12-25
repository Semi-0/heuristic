(ns world.source
  "Optional source-level actions. Generated text runs only in the isolated worker."
  (:require [propagators.compiler-2.runtime.session.extension :as ext]
            [world.primitives :as w]
            [world.program :as program]
            [world.situations :as sit]))

(defn join [base l r]
  (let [origin {:world base :parent :none :action :initial}
        replay #(reduce w/child origin (w/diff base %))]
    (try
      (let [result (sit/join origin (replay l) (replay r) [])]
        (get result :world :incompatible))
      (catch clojure.lang.ExceptionInfo _ :incompatible))))

(def bindings
  {'define-action #(program/definition :define %1 %2)
   'rewrite-action #(program/definition :rewrite %1 %2)
   'load-action (fn [text] {:op :load :source text})
   'world:load #(w/extend %1 {:op :load :source %2})
   'world:define #(w/extend %1 (program/definition :define %2 %3))
   'world:rewrite #(w/extend %1 (program/definition :rewrite %2 %3))
   'world:evaluate w/evaluate
   'world:bindings w/bindings
   'world:source w/sources
   'world:diff w/diff
   'world:join join})

(def extension
  (ext/extension-bundle
   {:id ::source :effects []
    :bindings (mapv (fn [[sym f]] [sym (w/data-operator f)]) bindings)}))
