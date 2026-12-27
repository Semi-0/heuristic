;; Replay observations at the isolated author port. No request or grant is issued.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [[package events] *command-line-args*
      read-json #(json/read-str % :key-fn keyword)
      {:keys [library initial]} (read-json (slurp package))
      orders (with-open [r (clojure.java.io/reader events)]
               (into [] (comp (map read-json) (filter #(= "order" (:kind %)))
                              (map #(get-in % [:decision :observations]))) (line-seq r)))
      [opening work quiet] orders
      fault (first (filter #(= "invalid-action" (:kind (last (:timeline %)))) orders))
      elapsed #(get-in % [:clock :elapsed-ms])
      later (fn [board n] (-> board (update-in [:clock :elapsed-ms] + n)
                              (update-in [:clock :remaining-ms] - n)))
      waiting (-> work (later 300000)
                  (assoc :busy 1)
                  (assoc-in [:roster :ready] [])
                  (assoc-in [:roster :running] ["tool"]))
      origin [opening work]
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      check (fn [label history board expected]
              (let [result (a/propose! prepared pool
                             {:version (:turn board) :allow-restart true
                              :source [library initial] :origin history :observations board})
                    credits (get-in result [:plan :credits])]
                (println label (elapsed board) credits (get-in result [:brief :reason])
                         (:restart result) (:error result))
                (flush)
                (assert (and (:continuation result) (= credits expected)) result)
                result))]
  (try
    (assert (and (= ["architect"] (get-in opening [:roster :ready]))
                 (= ["tool"] (get-in work [:roster :ready]))
                 (< (elapsed fault) (elapsed waiting))))
    (let [first-offer (check :first [opening] work ["tool"])
          next-offer (check :same-deadline origin quiet ["tool"])
          rejected (check :failure origin fault ["tool" "architect"])
          timer (check :timer origin waiting ["architect"])
          reentry [(assoc fault :resume-at 1)]
          reviewing (-> fault (later 2000) (assoc :busy 1)
                        (assoc-in [:roster :running] ["architect"])
                        (assoc-in [:roster :consultants] []))
          pending (check :during reentry reviewing ["tool"])
          timeout (check :expired reentry (later reviewing 298000) ["tool"])
          yielded (check :yield reentry (later fault 5000) ["tool"])]
      (assert (and (:alarm first-offer) (:from-sample first-offer)
                   (= 300000 (get-in first-offer [:plan :wake-ms]))
                   (:resample next-offer)
                   (= (elapsed waiting) (+ (elapsed quiet) (get-in next-offer [:plan :wake-ms])))))
      (assert (= ["event" "elapsed"] (mapv #(get-in % [:brief :reason]) [rejected timer])))
      (assert (= [1 1] (mapv :restart [rejected timer])))
      (assert (= ["tool" "architect"] (get-in timer [:plan :team])))
      (assert (and (= ["architect" "tool"] (get-in pending [:plan :team]))
                   (= 298000 (get-in pending [:plan :wake-ms]))
                   (= ["tool"] (get-in timeout [:plan :team])) (not (:alarm timeout))
                   (not (:restart yielded)) (= 300000 (get-in yielded [:plan :wake-ms]))))
      (check :single origin (assoc fault :capacity 1) ["architect"])
      (check :full origin (assoc waiting :capacity 1) [])
      (check :last-call origin (assoc fault :calls-free 1) ["tool"])
      (check :last-grant origin (assoc fault :remaining 1) ["tool"])
      (check :too-late origin (assoc-in fault [:clock :remaining-ms] 29999) ["tool"])
      (check :correction [opening] (assoc opening :rejected 1) ["architect"])
      (check :exhausted [opening] (assoc opening :rejected 2) [])
      (println "PASS recorded failure, absolute wake, lease retention, review bounds and restart"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
