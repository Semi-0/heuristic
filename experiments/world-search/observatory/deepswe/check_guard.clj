;; Replay the agent's real revision, then advance clocks on the same ledger.
(require '[clojure.data.json :as json] '[clojure.string :as string]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[search.adapter :as search])
(defn decode [s] (json/read-str s :key-fn keyword))
;; Measure only this fixture's isolated child, never the application process.
(defn cpu-ms [^Process p]
  (with-open [tree (.descendants p)]
    (reduce max 0
      (for [^java.lang.ProcessHandle h (cons (.toHandle p) (iterator-seq (.iterator tree)))]
        (.toMillis (.orElse (.totalCpuDuration (.info h)) java.time.Duration/ZERO))))))
(defn monitor [query output]
  (fn [{:keys [^Process process] :as worker} request]
    (try
      (query worker request)
      (finally
        (let [alive (.isAlive process)
              info (cond-> {:pid (.pid process) :alive alive :cpu-ms (cpu-ms process)}
                     (not alive) (assoc :exit (.exitValue process)))]
          (spit (str output ".cpu") (str (json/write-str info) "\n") :append true))))))

(let [[file output] *command-line-args*
      {:keys [library source board]} (decode (slurp file))
      measure (monitor iso/query! output)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      authors (get-in board [:roster :authors])
      mail (zipmap (conj authors "architect") (repeatedly #(java.util.concurrent.LinkedBlockingQueue.)))
      runtime (rt/open! prepared {:roles (into ["architect"] authors) :capacity 4 :remaining 32}
                (fn [{:keys [role]}] (.take (mail role))) nil)
      offset (get-in board [:clock :elapsed-ms])
      timeline (atom (:timeline board))
      regs (atom {})
      receive (fn [role status]
                (when (= status "accepted") (.put (mail role) :answer))
                (let [r (rt/receive! runtime 5000)]
                  (assert (= [role status] [(second (:request r)) (:status r)]) (select-keys r [:status :request]))))
      sample (fn [ms who kind]
               (let [first? (zero? ms)
                     ready (conj authors "architect")
                     ledger (rt/observe! runtime ready [])
                     running (mapv :role (remove (comp (set (:draining ledger)) :request) (:busy ledger)))
                     roster (assoc (:roster board) :ready (filterv (set (:ready ledger)) authors)
                              :running running :consultants (if (some #{"architect"} running) [] ["architect"]))
                     _ (when kind (swap! timeline #(vec (take-last 8 (conj % {:id (inc (:id (peek %)))
                               :ms (+ offset ms) :source who :kind kind})))))
                     facts (assoc (merge board @regs) :turn (inc (:version ledger)) :roster roster
                             :clock (assoc (:clock board) :elapsed-ms (+ offset ms) :remaining-ms (- 2400000 ms))
                             :timeline @timeline :calls-free (:remaining ledger))
                     input (assoc (rt/sample runtime (when first? [library source]) facts) :allow-restart true)
                     r (with-redefs [iso/query! measure] (a/propose! prepared pool input))
                     _ (assert (and (:continuation r) (:plan r)) (select-keys r [:error :version]))
                     result (rt/submit! runtime input r)
                     brief (:brief r)
                     saved (into {} (filter #(string/starts-with? (name (key %)) "save-") brief))
                     row (merge (select-keys r [:plan :resample :alarm :brief :reused :phases-ns])
                           {:ms ms :kind kind :issued (mapv :role (:issued result)) :status (:status result)
                            :cancel (mapv second (:cancel result)) :origin (count (:origin input))})]
                 (println ms kind (:status row) (:plan r) (:states brief) (:save-due-ms brief) (:origin row))
                 (flush)
                 (spit output (str (json/write-str row) "\n") :append true)
                 (assert (and (= "scheduled" (:status result)) (seq saved)))
                 (reset! regs {:measurements saved})
                 row))
      review (fn [ms signal]
               (let [r (sample ms "session" "timer")]
                 (assert (= ["architect"] (:issued r)))
                 (receive "architect" "accepted")
                 (sample (+ 1000 ms) "architect" signal)))]
  (try
    (let [r (sample 0 nil nil)]
      (assert (and (= ["late"] (:issued r)) (= 60000 (get-in r [:plan :wake-ms]))
                   (= [0 0 0 (+ offset 900000)] (get-in r [:brief :save-due-ms])))))
    (let [p (review 60000 "signal-pause-late")]
      (assert (= ["late"] (:cancel p)))
      (receive "late" "retired"))
    (let [r (review 120000 "signal-resume-late")]
      (assert (and (= ["late"] (:issued r)) (= (+ offset 900000) (get-in r [:brief :save-due-ms 3])))))
    (receive "late" "accepted")
    (let [changed (sample 155000 "late" "refutation")]
      (assert (and (= ["architect" "tool"] (:issued changed)) (not (:resample changed))
                   (= (+ offset 1055000) (get-in changed [:brief :save-due-ms 2])))))
    (receive "architect" "accepted")
    (let [hint (sample 170000 "architect" "signal-hint-tool")]
      (assert (and (seq (get-in hint [:brief :replies 2])) (= 2 (:origin hint))
                   (= (+ offset 1055000) (get-in hint [:brief :save-due-ms 2])))))
    (let [end (sample 1055000 "session" "timer")]
      (assert (and (= ["tool"] (:cancel end)) (= ["architect"] (:issued end))
                   (= "expired" (get-in end [:brief :states 2])))))
    (receive "tool" "retired")
    (receive "architect" "accepted")
    (let [done (sample 1056000 "architect" "yield")]
      (assert (and (empty? (:issued done)) (empty? (get-in done [:plan :team])) (not (:alarm done)))))
    (println "PASS attached monitoring, pause/resume, inherited clock, DDB switch, hint, expiry and closure")
    (finally (rt/close! runtime) (iso/shutdown! pool) (shutdown-agents))))
