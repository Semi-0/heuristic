(ns search.render
  "Render one finite model's actual search to an offline HTML file."
  (:require [search.adapter :as search]
            [search.model :as model]
            [search.tree :as tree]))

(defn -main [& [file goal output]]
  (when-not (and file goal output)
    (throw (ex-info "Usage: -m search.render MODEL GOAL TREE.html" {})))
  (let [source (slurp file)
        m (model/declare-model (search/prepare) source)
        attached (model/attach m (get (:ports m) (symbol goal)))
        ready (reduce model/supply attached (model/implementations source))
        report (tree/run (:session ready))]
    (spit output (tree/html report))
    (prn (select-keys report [:status :answers :tells :recoveries]))
    (println (count (:tree report)) "visited or pruned decision prefixes")))
