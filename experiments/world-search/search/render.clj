(ns search.render
  "Run a complete finite DDB model and optionally render its decision tree."
  (:require [search.adapter :as search]
            [search.model :as model]
            [search.tree :as tree]
            [world.primitives :as world]))

(defn -main [& args]
  (when-not (<= 1 (count args) 2)
    (throw (ex-info "Usage: MODEL.lain [TREE.html]" {})))
  (let [[file output] args
        {session :session view :output} (model/prepare-question (search/prepare) (slurp file))
        settled (world/start session)
        report (world/base (world/result settled "question"))]
    (prn (select-keys report [:status :answers :tells :recoveries]))
    (when (= view "projection")
      (println (world/base (world/result settled view))))
    (when output
      (spit output (tree/html report))
      (println (count (:tree report)) "visited or pruned decision prefixes"))))
