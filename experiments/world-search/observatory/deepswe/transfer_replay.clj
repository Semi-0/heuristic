;; Rebuild the public transfer timeline from the two recorded Lain streams
;; and the audited clocks. Raw observations and model replies stay private.
(require '[clojure.java.io :as io] '[observatory.trace :as t]
         '[observatory.allocation :as a] '[observatory.allocation-trace :as trace]
         '[search.adapter :as s] '[observatory.site :as site])
(let [[root context] *command-line-args*
      read-events (fn [path] (t/read-events (io/file path)))
      events (read-events context)
      ledger (read-events (io/file root "isolated/ddb/leases.jsonl"))
      times (read-events (io/file root "timing.jsonl"))
      final (trace/replay (a/prepare (s/prepare)) ledger)
      verified (= "verified" (:action (last events)))]
  (doseq [stream [events ledger times]]
    (assert (and (= (range (count stream)) (map :seq stream)) (apply <= (map :ms stream))))
    (println (:type (first stream)) (count stream) (:action (last stream))))
  (assert (and (= 3 (count (filter :packet events)))
               (= 1 (count (filter #(= "withdraw" (:action %)) events)))
               (or verified (= "closed" (:action (last events))))
               (= verified (:sealed final))
               (empty? (:busy final)) (zero? (:remaining final))
               (= 4 (count times))
               (= (:ms (last times)) (reduce + (map :duration times)))
               (= (:baseline (last times)) (reduce + (map :prior times)))))
  (println "Verified" verified "idle" (:idle (last ledger)) "remaining" (:remaining final))
  (site/export! (io/file root "replay.html")
                [{:name "ranking" :events events}
                 {:name "grants" :events (assoc-in ledger [0 :title] "Grants")}
                 {:name "clocks" :events times}]))
(shutdown-agents)
