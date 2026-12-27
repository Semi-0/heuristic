;; Include the two projected timelines only. No private file or diff contents.
(require '[clojure.java.io :as io] '[observatory.trace :as t] '[observatory.site :as site])
(let [[root] *command-line-args*
      read-stream (fn [id] (t/read-events (io/file root "view" (str id ".jsonl"))))
      accepted (read-stream "reference")
      interrupted (read-stream "loss")]
  (doseq [stream [accepted interrupted]]
    (assert (= (range (count stream)) (map :seq stream)))
    (assert (apply <= (map :ms stream)))
    (assert (every? #(<= (reduce + (vals (:units %))) 8) stream))
    (assert (empty? (:units (last (filter :units stream))))))
  (assert (= ["split" "check" "check" "retain" "promote"] (vec (keep :effect accepted))))
  (assert (= [false true] (mapv :pass (filter #(= "screened" (:action %)) accepted))))
  (assert (= 1 (:grade (last accepted))))
  (assert (= ["lost" "recovered" "removed"] (mapv :action (take-last 3 interrupted))))
  (assert (not-any? :grade interrupted))
  (site/export! (io/file root "replay.html")
    [{:name "reference" :events accepted} {:name "loss" :events interrupted}]))
