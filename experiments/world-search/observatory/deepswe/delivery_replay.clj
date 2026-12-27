;; Combine only projected events with the redacted context and allocation traces.
(require '[observatory.allocation :as a] '[observatory.allocation-trace :as trace]
         '[observatory.trace :as t] '[observatory.site :as site] '[search.adapter :as s]
         '[clojure.java.io :as io])
(let [[root context grants] *command-line-args*
      prepared (a/prepare (s/prepare))
      projected (fn [id] (t/read-events (io/file root "view" (str id ".jsonl"))))
      ddb (projected "work")
      native (projected "native")
      times (projected "comparison")
      views (t/read-events (io/file context))
      ledger (t/read-events (if grants (io/file grants) (io/file root "pair/ddb/task/leases.jsonl")))
      final (trace/replay prepared ledger)]
  (doseq [stream [ddb views ledger native times]]
    (assert (and (= (range (count stream)) (map :seq stream)) (apply <= (map :ms stream))))
    (println (:type (first stream)) (count stream) (:action (last stream))))
  (doseq [[stream field amount] [[ddb :ms :duration] [native :baseline :prior]]]
    (assert (= (:wall (last stream)) (:ms (last stream)) (field (last times))
               (reduce + (map amount times))))
    (assert (= ["submitted" "released" "graded"] (mapv :action (take-last 3 stream))))
    (assert (= {} (:units (last (butlast stream)))))
    (assert (= 1 (:grade (last stream)))))
  (assert (and (= "verified" (:action (nth ddb (- (count ddb) 4))))
               (= "verified" (:action (last views)))
               (empty? (:busy final)) (= 1 (:remaining final)) (:sealed final)))
  (site/export! (io/file root "replay.html")
    [{:name "work" :events (assoc-in ddb [0 :title] "DDB delivery")}
     {:name "selection" :events views}
     {:name "grants" :events (assoc-in ledger [0 :title] "Grants")}
     {:name "native" :events native}
     {:name "timing" :events times}]))
(shutdown-agents)
