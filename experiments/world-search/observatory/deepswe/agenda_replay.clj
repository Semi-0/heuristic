;; Recheck leases with the production Lain queries. Export only redacted
;; traces and fixed fixture labels. No benchmark traffic enters this view.
(require '[clojure.java.io :as io] '[clojure.data.json :as json]
         '[clojure.string :as str] '[observatory.trace :as t]
         '[observatory.allocation :as a] '[observatory.allocation-trace :as trace]
         '[observatory.site :as site] '[search.adapter :as s])
(let [[folder earlier] *command-line-args*
      report (json/read-str (slurp (io/file folder "audit.json")) :key-fn keyword)
      pair (if earlier
             (let [[baseline current] (:controls report)]
               (assert (= 4 (count (:controls report))))
               {:delegated baseline :feedback current})
             report)
      machine (a/prepare (s/prepare))
      traces
      (fn [id]
        (let [path (if (= id "baseline") (io/file earlier "feedback") (io/file folder id))
              ledger (t/read-events (io/file path "leases.jsonl"))
              board (trace/replay machine ledger)
              [file & more] (filter #(str/ends-with? (.getName %) "-context.jsonl")
                                    (file-seq (io/file path "replay")))
              contexts (t/read-events file)
              expected (if (= id "invalid") 2 14)
              issued (mapcat :issued ledger)]
          (assert (and (empty? more) (empty? (:busy board)) (= 4 (:idle (peek ledger)))
                       (= expected (- 24 (:remaining board)) (count issued) (count (filter :packet contexts)))
                       (= ["W1" "W1"] (mapv second (take 2 issued)))))
          (if (= id "invalid")
            (assert (and (not (:sealed board)) (= 2 (count (filter #(= "invalid" (:action %)) ledger)))))
            (assert (and (:sealed board)
                         (= 1 (count (filter #(= "verified" (:action %)) contexts)))
                         (= ["W2" "W3" "W5"] (mapv second (take 3 (drop 2 issued)))))))
          (println id (count ledger) "events," expected "grants," (:idle (peek ledger)) "idle")
          [{:name (str id "-grants") :events ledger}
           {:name (str id "-context") :events contexts}]))
      clock (fn [k i] (if (neg? i) 0 (Math/round (* 1000.0 (double (get-in pair [k :times i]))))))
      phases (mapv
               (fn [i [label detail]]
                 (let [delta #(- (clock % i) (clock % (dec i)))]
                   (cond-> {:seq i :ms (clock :feedback i) :baseline (clock :delegated i)
                            :type "phase" :detail detail :label label
                            :duration (delta :feedback) :prior (delta :delegated)}
                     (zero? i)
                     (assoc :title "The first solver grant" :mode "Offline"
                            :series (if earlier ["Original agenda" "Revised agenda"]
                                               ["Resolve on wake" "Retain resolution"])
                            :note (if earlier
                                    "First matched pair with scripted replies. Both used the same messages and verified file. The two repeat ledgers show the reverse order."
                                    "Scripted replies on temporary Git repositories. The second control also added slot feedback. Both produced the same verified file.")))))
               (range)
               [["First planning call" "All four roles are available. No solver has a grant."]
                ["Correction" "An empty truncated reply gives the planner a diagnostic. No solver starts."]
                ["Three solvers" "The accepted program starts two measurements and an independent path. One slot stays idle."]
                ["Combine evidence" "The program grants the product worker a turn after both measurements are shared."]
                ["Backjump" "The first product fails a check. Only the candidate assumption is refuted."]
                ["Reopen one branch" "The policy keeps the unit and revisits the value. The independent request is still in flight."]
                ["Prune" "DDB recognizes the identical failed patch and skips a second check."]
                ["Proof" "The revised product passes. Three premises justify handoff. The outstanding grant is withdrawn."]
                ["Retirement" "The late reply is discarded. All four slots are idle."]
                ["Fresh check" "The patch applies to a new Git repository. The product is 42."]])]
  (site/export! (io/file folder "replay.html")
                (into [{:name "timing" :events phases}]
                      (mapcat traces (if earlier ["feedback" "baseline" "invalid" "repeat" "original"]
                                         ["feedback" "delegated" "invalid"])))))
(shutdown-agents)
