;; These are aggregates of paired infrastructure measurements only.
(require '[clojure.java.io :as io] '[observatory.trace :as t] '[observatory.site :as site])
(let [[root] *command-line-args*
      stream (fn [id] (t/read-events (io/file root "view" (str id ".jsonl"))))
      tools (stream "elapsed")
      wall (stream "wall")]
  (doseq [xs [tools wall]]
    (assert (= (range 10) (map :seq xs)))
    (doseq [[end delta] [[:baseline :prior] [:ms :duration]]]
      (assert (= (map end xs) (rest (reductions + 0 (map delta xs)))))))
  (assert (= (map :label tools) (map :label wall)))
  (doseq [[a b] (map vector tools wall)]
    (assert (and (< (:prior a) (:prior b)) (< (:duration a) (:duration b)))))
  (site/export! (io/file root "replay.html")
    [{:name "tools" :events tools} {:name "wall" :events wall}]))
