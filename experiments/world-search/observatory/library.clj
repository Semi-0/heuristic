(ns observatory.library
  (:require [observatory.trace :as trace]
            [propagators.compiler-2.runtime.session.extension :as ext]
            [search.adapter :as search]
            [world.primitives :as w]
            [world.source :as source]))

(def descriptors
  (into {'trace:apply #(or (trace/project %1 %2) :none)}
        (for [[prefix kinds] [["trace" [:goals :agents :worlds :continuations :evidence
                                        :recovery :source :combine :filter :project :record]]
                              ["view" [:graph :source :timeline :inspect :beside :below :tabs :link]]]
              k kinds]
          [(symbol (str prefix ":" (name k)))
           (fn [& args] {:kind k :args (vec args)})])))

(defn prepare [inputs]
  (let [library (ext/extension-bundle
                 {:id ::observatory :effects []
                  :bindings (mapv (fn [[sym f]] [sym (w/data-operator f)]) descriptors)})]
    (reduce w/library (w/prepare inputs [search/extension source/extension library])
            (concat search/libraries ["observatory/api.lain"]))))
