;; Synthetic time on an observed board. Reconstruct in the ordinary isolated
;; evaluator, with no live model, shell, wall clock sleeps or kernel changes.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso] '[search.adapter :as search])
(let [[cfg history] *command-line-args*
      library (:library (json/read-str (slurp cfg) :key-fn keyword))
      events (map #(json/read-str % :key-fn keyword) (str/split-lines (slurp history)))
      initial (second (filter #(= "order" (:kind %)) events))
      board (get-in initial [:decision :observations])
      script (:source initial)
      peer "(delegation:job strategy:observations \"second\" \"late\" 25000 \"Independent\")"
      both (str/replace script "(data:vector scout)" (str "(data:vector scout " peer ")"))
      elapsed #(-> board (update-in [:clock :elapsed-ms] + %) (update-in [:clock :remaining-ms] - %))
      evidence (update (elapsed 3000) :timeline conj {:source "left" :kind "trial" :id 2 :exit 0 :ms 3000})
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      sample (fn [src b prior] (a/propose! prepared pool {:source [library src] :version 1
                                                           :observations b :origin prior}))
      check (fn [label src b prior expected delay]
              (let [r (sample src b prior)]
                (println label (select-keys r [:error :resample :plan :brief]))
                (flush)
                (if expected
                  (assert (and (:continuation r) (:alarm r) (= expected (get-in r [:plan :credits]))
                               (= delay (get-in r [:plan :wake-ms]))) label)
                  (assert (and (:error r) (nil? (:plan r))) label))
                r))]
  (try
    (assert (str/includes? script "10000"))
    (let [opened (check :parallel both board nil ["left" "late"] 10000)
          sampled (check :early both evidence [board] ["left" "late"] 7000)
          stale (check :duplicate both (assoc (elapsed 4000) :timeline (:timeline evidence))
                       [board evidence] ["left" "late"] 6000)
          fired (check :expiry both (assoc (elapsed 10000) :timeline (:timeline evidence))
                       [board evidence] ["late" "right"] 15000)]
      (assert (and (:resample stale) (not (:resample sampled))
                   (= (get-in opened [:brief :due-ms]) (get-in sampled [:brief :due-ms]))
                   (= (get-in opened [:brief :due-ms 1]) (get-in fired [:brief :due-ms 0])))))
    ;; Re-enter a timed plan with fresh evidence and a free reviewer.
    ;; A second alarm must neither extend the first nor drop the worker.
    (let [base (str/replace script "(define plan " "(define monitored ")
          consult (fn [ms] (str base "\n(define plan (plan:consult-once (plan:always true) "
                                ms " monitored))"))
          ready (assoc-in evidence [:roster :consultants] ["architect"])
          pending (fn [t] (-> (elapsed t) (assoc :timeline (:timeline ready) :busy 1)
                               (assoc-in [:roster :running] ["architect"])))
          a (check :worker-first (consult 30000) ready [board] ["left" "architect"] 7000)
          b (check :review-first (consult 2000) ready [board] ["left" "architect"] 2000)
          c (check :both-live (consult 2000) (pending 4000) [board ready] ["left"] 1000)
          d (check :stop-review (consult 2000) (pending 5000) [board ready] ["left"] 5000)
          e (check :after-job (consult 2000) (assoc (elapsed 10000) :timeline (:timeline ready))
                   [board ready] ["right"] 60000)]
      (assert (and (= ["measure"] (get-in a [:brief :jobs]) (get-in b [:brief :jobs]))
                   (= (get-in b [:brief :due-ms]) (get-in c [:brief :due-ms]) (get-in d [:brief :due-ms]))
                   (= #{"architect" "left"} (set (get-in c [:plan :team])))
                   (= ["left"] (get-in d [:plan :team]))
                   (= ["finish"] (get-in e [:brief :jobs]))))
      (check :reserve-worker (consult 2000) (assoc ready :calls-free 1) [board] ["left"] 7000)
      (check :no-advisor (consult 2000) evidence [board] ["left"] 7000))
    (let [base (str/replace script "(define plan " "(define monitored ")
          capped (str base "\n(define focus (plan:consult-once (plan:always true) 2000 monitored))"
                      "\n(define worker (plan:map-offers (generation:for \"left\" (plan:always 72)) focus))"
                      "\n(define prior-limit (plan:map-offers (generation:for \"left\" (plan:always 96)) worker))"
                      "\n(define tokens (network [rows b] (+ 512 (data:count rows))))"
                      "\n(define plan (plan:map-offers (generation:for \"architect\" tokens) prior-limit))")
          b (assoc board :output-min 16 :output-max 1024)
          next (-> evidence (assoc :output-min 16 :output-max 1024)
                   (assoc-in [:roster :consultants] ["architect"]))
          initial (check :output-budget capped b nil ["left"] 10000)
          changed (check :parallel-budget capped next [b] ["left" "architect"] 2000)
          keep [{:role "left" :tokens 96}]]
      (assert (= keep (:outputs initial)))
      (assert (= (conj keep {:role "architect" :tokens 513}) (:outputs changed)))
      (check :fixed-profile capped board nil nil nil)
      (check :over-cap capped (assoc b :output-max 95) nil nil nil)
      (check :under-minimum capped (assoc b :output-min 97) nil nil nil))
    (check :no-report script (elapsed 11000) [board] ["tool"] 60000)
    (check :clipped script (assoc-in board [:clock :remaining-ms] 1200) nil ["left"] 1200)
    (let [plain "(define plan (plan:recall (data:vector \"turn-1\") (plan:team (data:vector \"right\"))))"
          wrapped (str/replace script "(define plan " "(define current-plan ")
          timed (str wrapped "\n(define plan (plan:recall (data:vector \"turn-1\") current-plan))")
          answer (sample plain board nil)
          next (check :recall timed (elapsed 11000) [board] ["tool"] 60000)]
      (println :ordinary (select-keys answer [:error :plan :brief]))
      (assert (and (= ["right"] (get-in answer [:plan :credits]))
                   (= ["turn-1"] (get-in answer [:brief :recall]) (get-in next [:brief :recall]))
                   (= ["recover"] (get-in next [:brief :jobs])))))
    ;; Re-enter the actual plan from a one-word review. Only this plan
    ;; decides what the label means. A peer can say the same word.
    (let [source (str "(define pick (plan:seen (data:record :source \"architect\" :kind \"signal-expand\")))"
                      "(define team (plan:dispatch (data:vector \"left\")))"
                      "(define more (plan:team (data:vector \"right\" \"late\")))"
                      "(define choose (plan:when pick (plan:always more) (plan:always :stay)))"
                      "(define base (plan:route team choose))"
                      "(define q (network [rows b] (if (< 0 (data:count rows)) \"Expand?\" \"No change?\")))"
                      "(define plan (plan:ask-once (plan:always true) 12000 q base))")
          ready (assoc-in evidence [:roster :consultants] ["architect"])
          answer (fn [role] (update ready :timeline conj {:source role :kind "signal-expand" :id 3 :ms 3100}))
          opening (sample source board nil)
          invited (check :question source ready [board] ["left" "architect"] 12000)
          forged (sample source (answer "left") [board ready])
          changed (sample source (answer "architect") [board ready])
          repeat (sample source (answer "architect") [board ready (answer "architect")])]
      (assert (and (nil? (:brief opening)) (= "Expand?" (get-in invited [:brief :question]))
                   (= ["left"] (get-in forged [:plan :credits])) (nil? (:brief forged))
                   (= ["right" "late"] (get-in changed [:plan :credits]) (get-in repeat [:plan :credits]))
                   (nil? (:brief changed)) (nil? (:brief repeat)))))
    (let [with-views (str (str/replace script "(define plan " "(define current-plan ")
                          "\n(define by-event (plan:seen (data:record :source \"left\" :kind \"trial\" :exit 0)))"
                          "\n(define describe (plan:when by-event journal:provenance (plan:always (data:vector))))"
                          "\n(define keys-on-arrival (plan:when by-event (plan:always (data:vector \"turn-1\"))"
                          " (plan:always (data:vector))))"
                          "\n(define decorated (plan:catalog describe current-plan))"
                          "\n(define plan (plan:recall-by keys-on-arrival decorated))")
          open (check :initial-index with-views board nil ["left"] 10000)
          changed (check :index-on-evidence with-views evidence [board] ["left"] 7000)
          expired (check :index-after-expiry with-views (assoc (elapsed 11000) :timeline (:timeline evidence))
                         [board evidence] ["right"] 60000)]
      (assert (and (= [] (get-in open [:brief :catalog]) (get-in open [:brief :recall]))
                   (= ["worker" "exit" "unverified_label"] (get-in changed [:brief :catalog])
                      (get-in expired [:brief :catalog]))
                   (= ["turn-1"] (get-in changed [:brief :recall]) (get-in expired [:brief :recall]))
                   (= ["finish"] (get-in expired [:brief :jobs])))))
    (doseq [[label s] [[:zero (str/replace script "10000" "0")]
                       [:negative (str/replace script "10000" "-1")]
                       [:no-estimate (str/replace script "10000 " "")]
                       [:duplicate-id (str/replace both "\"second\"" "\"measure\"")]
                       [:duplicate-role (str/replace both "\"late\"" "\"left\"")]
                       [:unknown (str/replace script "\"left\"" "\"stranger\"")]]]
      (check label s board nil nil nil))
    (finally (iso/shutdown! pool)(shutdown-agents))))
