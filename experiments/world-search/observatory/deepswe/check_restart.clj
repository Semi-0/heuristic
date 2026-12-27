;; Exercise the declaration in the isolated evaluator, including replacement.
;; The only inputs are an installed portfolio and synthetic observations.
(require '[clojure.data.json :as json]
         '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[observatory.isolate :as iso]
         '[observatory.solve-port :as port]
         '[search.adapter :as search])

(def roles ["north" "west" "east"])
(defn board [& events]
  {:remaining 12 :busy 0 :capacity 3 :refutations 0
   :roster {:authors roles :goals roles :ready roles :running [] :repair [] :done [] :withdrawn []}
   :timeline (into [{:kind "open" :source "session" :id 1 :ms 0}] events)})
(def base (board))
(def hit {:kind "trial" :source "north" :exit 0 :id 2 :ms 1})
(def miss {:kind "trial" :source "west" :exit 1 :id 3 :ms 2})
(def picked (board hit miss))
(def rejected (board hit miss {:kind "refutation" :source "north" :id 4 :ms 3}))
(defn credits [r] (get-in r [:plan :credits]))

(defn admission [prepared]
  (let [initial {:source "source" :origin [base picked] :prior []}
        runtime (rt/open! prepared {:roles roles :capacity 1 :remaining 3 :callback initial}
                          (fn [_] (throw (ex-info "Unexpected grant" {}))) nil)
        sample (assoc (rt/sample runtime nil rejected) :allow-restart true)
        offer {:version (:version sample) :continuation true :restart 0
               :plan {:team [] :credits [] :wake-ms 500}}]
    (try
      (assert (try (port/schedule! {:rt runtime} {:observations {:resume-at 0}}) false
                   (catch clojure.lang.ExceptionInfo _ true)))
      (doseq [bad [(assoc offer :resample true) (dissoc offer :continuation)
                   (assoc offer :restart -1) (assoc offer :restart 65536)
                   (assoc offer :restart "0") (assoc offer :restart {})]]
        (assert (= "invalid" (:status (rt/submit! runtime sample bad)))))
      (doseq [bad [(dissoc sample :allow-restart) (dissoc sample :origin)
                   (update sample :observations dissoc :timeline)
                   (update sample :observations dissoc :roster)]]
        (assert (= "invalid" (:status (rt/submit! runtime bad offer)))))
      (assert (= "stale" (:status (rt/submit! runtime sample (update offer :version inc)))))
      (assert (= initial (:callback @(:author runtime))))
      (assert (= "scheduled" (:status (rt/submit! runtime sample offer))))
      (assert (= [(assoc (:observations sample) :resume-at 0)] (get-in @(:author runtime) [:callback :origin])))
      (assert (= 3 (:remaining @(:board runtime))))
      (println "Reserved input, stale and invalid offers rejected. Zero label accepted. No calls spent.")
      (finally (rt/close! runtime)))))

(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 4)
      source #(str (:library config) "\n(define plan " % ")")
      query #(a/propose! prepared pool (assoc %1 :version 1 :observations %2 :allow-restart true))
      policy "(plan:compact-reserve \"north\" \"west\" (plan:team (data:vector \"east\")))"
      original {:source (source policy) :origin [base picked]}]
  (try
    (admission prepared)
    (let [reply (query original rejected)
          sample (assoc original :observations rejected)
          callback (:callback (rt/next-author {:retained [:old]} sample reply))
          busy (-> rejected (assoc :capacity 1 :busy 1)
                   (assoc-in [:roster :ready] ["east"]) (assoc-in [:roster :running] ["west"]))
          waiting (query callback busy)
          ready (query callback rejected)]
      (assert (and (= ["east"] (credits reply) (credits ready)) (= 1 (:restart reply))
                   (= [] (:retained reply) (:prior callback)) (= 1 (count (:origin callback)))) reply)
      (assert (and (false? (:reused waiting)) (:resample waiting) (= [] (credits waiting))
                   (= ["west"] (get-in waiting [:plan :team])) (:reused ready)) [waiting ready])
      (assert (:error (a/propose! prepared pool (assoc sample :version 1))))
      (println "Exhaustion cleared retention. Fresh capacity and readiness control the new grants. Opt-in required."))
    ;; A second author sets a different label and keeps the selected Situation.
    (let [program "(plan:entry 17
                     (let-cell [race]
                       (define race (plan:race \"north\" \"west\" (plan:team (data:vector))))
                       (plan:run (data:get race :open)
                         (network [rows board]
                           (plan:restart 17 ((data:get race :resume) rows board)))))
                     (plan:reuse \"west\" \"east\"))"
          first-choice {:source (source program) :origin [base] :observations picked}
          selected (query first-choice picked)
          callback (:callback (rt/next-author {} first-choice selected))
          rebound (query callback rejected)]
      (assert (and (= 17 (:restart selected)) (= ["north"] (credits selected))
                   (= [:load] (mapv :op (:prior callback))) (false? (:reused rebound))
                   (= ["west"] (credits rebound))) [selected rebound])
      (println "An independently authored label retained the chosen selector for two different roles."))
    (let [program "(plan:entry 11 (plan:team (data:vector))
                     (plan:run (plan:dispatch (data:vector))
                       (network [rows b]
                         (allocation:resample
                           (allocation:workers b (data:vector) (data:count rows))))))"
          callback {:source (source program) :origin [(assoc picked :resume-at 11)]}
          count-rows #(get-in (query callback %) [:plan :wake-ms])]
      (assert (= 0 (count-rows picked)))
      (assert (= 1 (count-rows rejected)))
      (println "Old events cannot satisfy a new wake. Fresh observations remain visible."))
    (finally (iso/shutdown! pool) (shutdown-agents))))
