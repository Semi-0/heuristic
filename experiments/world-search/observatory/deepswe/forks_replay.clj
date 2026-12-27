;; Only redacted timings, policy source and grant transitions enter the page.
(require '[clojure.java.io :as io] '[observatory.trace :as t] '[observatory.site :as site])
(let [[root] *command-line-args*
      read-stream (fn [id] (t/read-events (io/file root "view" (str id ".jsonl"))))
      times (read-stream "timing")
      work (read-stream "work")]
  (doseq [stream [times work]]
    (assert (= (range (count stream)) (map :seq stream)))
    (assert (apply <= (map :ms stream))))
  (doseq [[end delta] [[:baseline :prior] [:ms :duration]]]
    (assert (= (map end times) (rest (reductions + 0 (map delta times))))))
  (assert (every? #(<= (reduce + (vals (:units %))) 8) work))
  (assert (= 5 (apply max (map (comp count :units) work))))
  (assert (and (= "removed" (:action (last work))) (empty? (:units (last work)))))
  (site/export! (io/file root "replay.html")
    [{:name "timing" :events times} {:name "work" :events work}]))
