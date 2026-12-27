;; Replay the direct opening in a clean evaluator. Only observations vary.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [[package events] *command-line-args*
      read-json #(json/read-str % :key-fn keyword)
      {:keys [library]} (read-json (slurp package))
      orders (with-open [r (clojure.java.io/reader events)]
               (into [] (comp (map read-json) (filter #(= "order" (:kind %)))) (line-seq r)))
      [opening work] (map #(get-in % [:decision :observations]) (rest orders))
      elapsed #(get-in % [:clock :elapsed-ms])
      later (fn [board n] (-> board (update-in [:clock :elapsed-ms] + n)
                              (update-in [:clock :remaining-ms] - n)
                              (update :turn inc)))
      reject (fn [board id role]
               (update board :timeline conj {:id id :source role :kind "refutation" :ms (elapsed board)}))
      rejected (-> work (later 1000) (reject 2 "right"))
      second-fault (-> rejected (later 10000) (reject 3 "tool"))
      pending (-> second-fault (later 10000) (assoc :busy 1)
                  (assoc-in [:roster :ready] ["right" "tool" "left"])
                  (assoc-in [:roster :running] ["late"]))
      deadline (later pending 25000)
      with-tool (-> pending (assoc :busy 0)
                    (assoc-in [:roster :running] [])
                    (assoc-in [:clock :workers :late :tool-ms] 0))
      program (:source (second orders))
      restart "(define plan (plan:review-after (plan:always true) (plan:always 45000) 300000
                 (plan:run (plan:dispatch (data:vector \"right\"))
                   (network [rows b]
                     (plan:restart 4 (allocation:resample ((plan:dispatch (data:vector \"tool\")) b)))))))"
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      check (fn [label code origin board expected]
              (let [result (a/propose! prepared pool
                             {:version (:turn board) :allow-restart true
                              :source [library code] :origin origin :observations board})
                    credits (get-in result [:plan :credits])]
                (println label credits (get-in result [:plan :wake-ms]) (:resample result) (:error result))
                (flush)
                (assert (and (:continuation result) (= credits expected)) result)
                result))]
  (try
    (let [initial [opening]
          active [opening rejected second-fault]
          first (check :quiet program initial work ["right"])
          next (check :failure program initial rejected ["tool"])
          third (check :advance program [opening rejected] second-fault ["late"])
          busy (check :working program active pending [])
          tool (check :tool program active with-tool [])
          invite (check :due program active deadline ["architect"])
          single (check :full program active (assoc deadline :capacity 1) [])
          alone (check :idle program active (assoc-in with-tool [:clock :workers :late] {}) ["architect"])
          changed (check :restart restart initial rejected ["tool"])]
      (assert (and (= 4 (:restart changed)) (not (:alarm changed))))
      (assert (and (:resample first) (not (:alarm first)) (not (:resample next))))
      (doseq [[decision board] [[next rejected] [third second-fault] [busy pending] [tool with-tool]]]
        (assert (and (:from-sample decision)
                     (= (+ (elapsed rejected) 45000)
                        (+ (elapsed board) (get-in decision [:plan :wake-ms]))))))
      (assert (and (:resample busy) (:resample tool)
                   (= ["late" "architect"] (get-in invite [:plan :team]))
                   (= ["late"] (get-in single [:plan :team]))
                   (= (min 300000 (get-in pending [:clock :remaining-ms])) (get-in alone [:plan :wake-ms]))
                   (= (min 300000 (get-in deadline [:clock :remaining-ms])) (get-in invite [:plan :wake-ms]))))
      (println "PASS one delay across two backjumps, pending worker, tool, capacity and early exhaustion"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
