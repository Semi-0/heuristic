;; The ordinary isolated policy evaluator and scheduler with controlled
;; transport deliveries. A withheld response stands for work still running.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))
(defn portable [x] (decode (json/write-str x)))

(defn exercise [prepared pool {:keys [library initial]} [opening work] output]
  (let [deliveries (java.util.concurrent.LinkedBlockingQueue.)
        call (fn [{:keys [role request]}]
               (if (= role "architect") (.take deliveries) :never))
        ;; Local worker threads wait until the owner stops their grant.
        invoke (fn [issue]
                 (if (= "architect" (:role issue)) (call issue)
                   (do (Thread/sleep 600000) :unexpected)))
        workers ["left" "tool"]
        runtime (rt/open! prepared {:roles (into ["architect"] (get-in work [:roster :authors]))
                                    :capacity 4 :remaining 32} invoke nil)
        timeline (atom [{:id 1 :ms 0 :source "session" :kind "open"}])
        seen (atom 1)
        registers (atom {})
        log! (fn [entry] (spit output (str (json/write-str entry) "\n") :append true))
        receipt! (fn [role status]
                   (let [reply (rt/receive! runtime 5000)]
                     (assert (and (= role (second (:request reply))) (= status (:status reply))
                                  (or (= status "accepted") (not (contains? reply :value))))
                             (select-keys reply [:request :status]))
                     (log! (select-keys reply [:request :status]))))
        wake! (fn [time sender kind]
                (let [first? (zero? time)
                      ready (if first? ["architect"] (conj workers "architect"))
                      snapshot (rt/observe! runtime ready [])
                      busy (mapv :role (remove (comp (set (:draining snapshot)) :request) (:busy snapshot)))
                      board (if first? opening work)
                      active (filterv (set (:ready snapshot)) workers)
                      roster (assoc (:roster board) :ready (if first? ["architect"] active)
                                    :running busy :repair [])
                      roster (if first? roster (assoc roster :consultants
                               (if (some #{"architect"} busy) [] ["architect"])))
                      _ (when sender (swap! timeline #(vec (take-last 8
                                  (conj % {:id (swap! seen inc) :ms time :source sender :kind kind})))))
                      facts (assoc (merge board @registers) :registers 1 :turn (inc (:version snapshot)) :roster roster
                                   :clock {:elapsed-ms time :remaining-ms (- 2400000 time)
                                           :workers (zipmap (map keyword (:clock-roles roster)) (repeat {}))}
                                   :timeline @timeline :calls-free (:remaining snapshot))
                      sample (assoc (rt/sample runtime (when first? [library initial]) facts)
                                    :allow-restart true)
                      response (a/propose! prepared pool sample)
                      reply (portable response)
                      _ (assert (<= (count (:origin sample)) 1))
                      _ (assert (and (:continuation reply) (:plan reply)) (select-keys reply [:error :version]))
                      decision (rt/submit! runtime sample response)
                      saved (into {} (filter #(clojure.string/starts-with? (name (key %)) "save-") (:brief reply)))
                      _ (when (and (= "scheduled" (:status decision)) (seq saved))
                          (assert (:resample reply))
                          (reset! registers {:measurements saved}))
                      result (merge (select-keys reply [:plan :alarm :brief :resample :phases-ns :reused])
                                    (select-keys decision [:status :issued :cancel])
                                    {:ms time :sender sender :kind kind :before busy
                                     :draining (:draining @(:board runtime))})]
                  (println time kind (:plan reply) (:status decision) (:states (:brief reply))
                           (quot (reduce + (map #(get-in reply [:phases-ns %] 0)
                                                [:world :bindings :source :result])) 1000000))
                  (flush)
                  (log! result)
                  (assert (= "scheduled" (:status decision)))
                  result))
        issued #(mapv :role (:issued %))
        command! (fn [t label]
                   (let [check (wake! t "session" "timer")]
                     (assert (= ["architect"] (issued check)) check)
                     (assert (string? (get-in check [:brief :question])))
                     (.put deliveries label)
                     (receipt! "architect" "accepted")
                     (wake! (+ t 1000) "architect" label)))]
    (try
      (let [first (wake! 0 nil nil)]
        (assert (and (= ["architect"] (issued first)) (:alarm first)
                     (= 900000 (get-in first [:plan :wake-ms]))))
        ;; A fork of the opening before its reply misses the 15 minute
        ;; cutoff. Never spend the first grant twice or invent workers.
        (let [sample (rt/sample runtime nil (-> work
                          (assoc :turn 3 :registers 1 :calls-free 31)
                          (assoc :timeline (conj @timeline {:id 2 :ms 900000 :source "session" :kind "timer"}))
                          (assoc-in [:clock :elapsed-ms] 900000)
                          (assoc-in [:roster :running] ["architect"])))
              fork (a/propose! prepared pool sample)]
          (assert (= {:team [] :credits [] :wake-ms 0} (:plan fork)) fork)
          (println "PASS opening timeout, no invented dispatch"))
        (.put deliveries "start")
        (receipt! "architect" "accepted"))
      (let [start (wake! 5000 nil nil)
            spoof (wake! 10000 "tool" "signal-pause-left")]
        (assert (and (= workers (issued start)) (empty? (:cancel spoof))
                     (= ["active" "outside" "active" "outside"] (get-in start [:brief :states]))
                     (= [905000 0 905000 0] (get-in start [:brief :save-due-ms]))
                     (= 55000 (get-in spoof [:plan :wake-ms])))))
      (let [pause (command! 65000 "signal-pause-left")]
        (assert (and (= "paused" (get-in pause [:brief :states 0]))
                     (= ["left"] (mapv second (:cancel pause)))
                     (= (:cancel pause) (:draining pause))))
        (receipt! "left" "retired"))
      (let [resume (command! 125000 "signal-resume-left")]
        (assert (and (= ["left"] (issued resume)) (= 905000 (get-in resume [:brief :save-due-ms 0])))))
      (let [hint (command! 185000 "signal-hint-left")]
        (assert (and (seq (get-in hint [:brief :replies 0])) (empty? (:cancel hint)))))
      (let [focus (command! 245000 "signal-focus-left")]
        (assert (and (= ["left"] (mapv second (:cancel focus)))
                     (= 546000 (get-in focus [:brief :save-due-ms 0])) (empty? (issued focus))))
        (receipt! "left" "retired")
        (let [renewed (wake! 247000 "left" "retired")]
          (assert (and (= ["left"] (issued renewed))
                       (= "active" (get-in renewed [:brief :states 0]))
                       (re-find #"reproducer" (get-in renewed [:brief :milestones 0]))))))
      (let [stop (command! 305000 "signal-stop-left")]
        (assert (= ["left"] (mapv second (:cancel stop))))
        (receipt! "left" "retired"))
      (let [reopen (command! 365000 "signal-resume-left")]
        (assert (and (empty? (issued reopen)) (= "stopped" (get-in reopen [:brief :states 0])))))
      (let [meeting (wake! 425000 "session" "timer")
            elapsed (wake! 545000 "session" "timer")]
        (assert (and (= ["architect"] (issued meeting))
                     (= ["architect"] (mapv second (:cancel elapsed)))))
        (receipt! "architect" "retired"))
      (let [deadline (wake! 905000 "session" "timer")]
        (assert (and (= ["tool"] (mapv second (:cancel deadline)))
                     (= "expired" (get-in deadline [:brief :states 2]))
                     (= ["architect"] (issued deadline))))
        (receipt! "tool" "retired")
        (.put deliveries "yield")
        (receipt! "architect" "accepted"))
      ;; Only a new expiry requests a final consultation. The prior live
      ;; trace kept scheduling reviews with nothing left to supervise.
      (let [done (wake! 906000 "architect" "yield")]
        (assert (and (empty? (issued done)) (empty? (get-in done [:plan :team]))
                     (not (:alarm done)) (not (get-in done [:plan :await-idle])))))
      (println "PASS planner and worker deadlines, pause, resume, reply, redirect, stop, retirement and idle closure")
      (finally (rt/close! runtime)))))

(let [[package boards output] *command-line-args*
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)]
  (try
    (exercise prepared pool (decode (slurp package)) (decode (slurp boards)) output)
    (finally (iso/shutdown! pool) (shutdown-agents))))
