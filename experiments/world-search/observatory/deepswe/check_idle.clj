;; Rebuild the wrapped callback across quiet, active and timed wakes.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [[package inputs] *command-line-args*
      read-json #(json/read-str (slurp %) :key-fn keyword)
      {:keys [library]} (read-json package)
      [{:keys [board wrapped]} multi] (read-json inputs)
      change (fn [b role]
               (let [t (inc (get-in b [:clock :elapsed-ms]))]
                 (-> b (update :turn inc) (update :remaining dec) (update :refutations inc)
                     (assoc-in [:clock :elapsed-ms] t) (update-in [:clock :remaining-ms] dec)
                     (update :timeline conj {:id (inc (:id (peek (:timeline b))))
                                             :source role :kind "refutation" :ms t}))))
      rejected (change board "tool")
      after (update rejected :turn inc)
      tool (assoc-in rejected [:clock :workers :late :tool-ms] 0)
      active (-> rejected (assoc :busy 1) (assoc-in [:roster :running] ["left"])
                 (assoc-in [:roster :ready] ["tool" "late"]))
      alt (:board multi)
      next (change alt "late")
      third (change next "left")
      variant (fn [reply]
                (str "(define plan (plan:when-idle (plan:always (plan:team (data:vector \"late\")))
                       (plan:run (plan:dispatch (data:vector \"tool\"))
                         (network [rows b]
                           (define quiet ((plan:dispatch (data:vector)) b)) "
                     reply "))))"))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      check (fn [label code origin b expected]
              (let [answer (a/propose! prepared pool
                             {:version (:turn b) :allow-restart true
                              :source [library code] :origin origin :observations b})
                    credits (get-in answer [:plan :credits])]
                (println label credits (:resample answer) (:alarm answer) (:restart answer) (:error answer))
                (flush)
                (assert (and (:continuation answer) (= credits expected)) answer)
                answer))]
  (try
    (let [await (check :tool wrapped [board] tool [])
          busy (check :busy wrapped [board] active [])
          _ (check :retiring wrapped [board] (assoc rejected :draining 1) [])
          _ (check :no-budget wrapped [board] (assoc rejected :remaining 0) [])
          _ (check :tool-done wrapped [board tool] after ["late"])
          _ (check :switched wrapped [board rejected] after ["late"])
          _ (check :both-rejected wrapped [board rejected] (change rejected "late") [])
          _ (check :original-resumes (:wrapped multi) [alt next] third ["tool"])
          _ (check :primary-exhausted (:wrapped multi) [alt next third] (change third "tool") [])
          stay (check :stale-failure wrapped [board] (assoc-in (update board :turn inc)
                                                        [:roster :ready] ["late"]) [])
          alarm (check :alarm (variant "(allocation:resample (review:at quiet 2000))") [board] rejected [])
          restart (check :restart (variant "(plan:restart 4 (allocation:resample quiet))") [board] rejected [])
          fallback (check :resample (variant "(allocation:resample quiet)") [board] rejected ["late"])]
      (assert (and (not (:resample await)) (not (:resample busy)) (:resample stay)
                   (= ["left"] (get-in busy [:plan :team]))
                   (:alarm alarm) (= 2000 (get-in alarm [:plan :wake-ms]))
                   (= 4 (:restart restart)) (not (:resample fallback))))
      (println "PASS 13 continuation checks"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
