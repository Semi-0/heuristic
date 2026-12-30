(ns examples.run
  (:require [clojure.java.io :as io]
            [search.adapter :as search]
            [world.primitives :as world]))

(defn -main [& [example]]
  (let [example (or example "one")
        text (slurp (io/resource (str "examples/" example ".lain")))]
    (case example
      ("world" "arithmetic" "situation")
      (let [s (world/start (world/source (world/prepare) "example" text))]
        (prn (world/base (world/result s "example"))))
      ("join" "proofs" "sequence" "alternatives" "recovery" "develop" "improve" "compete")
      (let [s (world/start (world/source (search/prepare) "example" text))]
        (prn (world/base (world/result s "example"))))
      ("one" "pythagorean" "hypotheses")
      (prn (dissoc (search/run (search/question (search/prepare) text)) :outputs :knowledge))))
  (shutdown-agents))
