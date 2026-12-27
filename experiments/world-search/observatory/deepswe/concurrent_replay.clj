;; Rebuild only from the redacted streams. Re-evaluate the Lain ledgers.
(require '[clojure.java.io :as io] '[clojure.string :as str] '[observatory.trace :as t]
         '[observatory.allocation :as a] '[observatory.allocation-trace :as trace]
         '[search.adapter :as s] '[observatory.site :as site])
(let [[root] *command-line-args*
      read-events (fn [path]
                    (let [events (t/read-events path)]
                      (assert (= (range (count events)) (map :seq events)))
                      (assert (apply <= (map :ms events)))
                      events))
      times (read-events (io/file root "timing.jsonl"))
      machine (a/prepare (s/prepare))
      views (fn [[dir title n]]
              (let [matches (filter #(str/ends-with? (.getName %) "-context.jsonl")
                                    (file-seq (io/file root dir "replay")))
                    _ (assert (= 1 (count matches)))
                    events (read-events (first matches))
                    ledger (read-events (io/file root dir "leases.jsonl"))
                    final (trace/replay machine ledger)]
                (assert (and (:sealed final) (empty? (:busy final)) (= 4 (:idle (last ledger)))
                             (= n (count (filter :packet events)) (- 4 (:remaining final)))
                             (= 1 (count (filter #(= "verified" (:action %)) events)))))
                (println title "idle" (:idle (last ledger)) "remaining" (:remaining final))
                [{:name dir :events (assoc-in events [0 :title] title)}
                 {:name (str dir "-grants") :events (assoc-in ledger [0 :title] (str title " grants"))}]))]
  (assert (and (= 6 (count times))
               (= (:ms (last times)) (reduce + (map :duration times)))
               (= (:baseline (last times)) (reduce + (map :prior times)))))
  (site/export! (io/file root "replay.html")
                (conj (vec (mapcat views [["overlap" "Concurrent" 4] ["serial" "Serial" 4]
                                          ["narrow" "Solver only" 3] ["stop" "Early proof" 2]]))
                      {:name "clocks" :events times})))
(shutdown-agents)
