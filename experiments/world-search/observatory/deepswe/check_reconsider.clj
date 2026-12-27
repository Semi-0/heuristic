;; Counterfactual offers on two archived Flash boards, plus altered event
;; windows and synthetic clocks. These tests cannot issue any grants.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as runtime]
         '[observatory.isolate :as iso] '[search.adapter :as search])
(let [[cfg history script] *command-line-args*
      library (:library (json/read-str (slurp cfg) :key-fn keyword))
      events (map #(json/read-str % :key-fn keyword) (str/split-lines (slurp history)))
      boards (keep #(when (= "order" (:kind %)) (get-in % [:decision :observations])) events)
      opening (second boards)
      seen (first (filter #(some (fn [e] (= "refutation" (:kind e))) (:timeline %)) boards))
      t0 (get-in opening [:clock :elapsed-ms])
      elapsed (- (get-in seen [:clock :elapsed-ms]) t0)
      base (str/replace (slurp script) " 20000 " " 60000 ")
      clock (fn [b n] (let [delta (- (+ t0 n) (get-in b [:clock :elapsed-ms]))]
                        (-> b (update-in [:clock :elapsed-ms] + delta)
                            (update-in [:clock :remaining-ms] - delta))))
      scheduled ["test" "independent"]
      switched ["independent" "repair"]
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      run (fn [tag code author b expected wake]
            (let [sample (assoc (or (:callback author) {:source [library code]})
                                :version 1 :observations b)
                  r (a/propose! prepared pool sample)
                  jobs (get-in r [:brief :jobs])
                  dates (get-in r [:brief :due-ms])]
              (println tag jobs dates (select-keys r [:error :plan :resample]))
              (flush)
              (assert (and (:continuation r) (:alarm r) (:from-sample r) (= jobs expected)
                           (= wake (get-in r [:plan :wake-ms]))
                           (= ["worker" "exit" "unverified_label"] (get-in r [:brief :catalog]))) tag)
              (when-let [i (first (keep-indexed #(when (= %2 "independent") %1) jobs))]
                (let [start (or (first (:origin sample)) b)]
                  (assert (= (+ (get-in start [:clock :elapsed-ms]) 120000) (dates i)) tag)))
              (runtime/next-author author sample r)))
      deadline (str/replace base "plan:delegate-on refuted" "plan:delegate")
      test-source (fn [s] (str/replace s "(data:column (attempts:failed rows) :source)"
                                "(data:vector \"right\" \"right\" \"other\")"))]
  (try
    (assert (and (pos? elapsed) (< elapsed 60000) (= "right" (:source (last (:timeline seen))))))
    (let [start (run :open base {} opening scheduled 60000)
          changed (run :saved-event base start seen switched 60000)
          same (run :duplicate base changed (clock seen (+ 1000 elapsed)) switched 59000)
          ignored (assoc-in seen [:timeline 1 :source] "left")
          stale (run :wrong-worker base start ignored scheduled (- 60000 elapsed))
          prior (run :already-seen base {} seen scheduled 60000)]
      (assert (= changed same))
      (assert (= prior (run :old-window base prior seen scheduled 60000)))
      (assert (:callback stale))
      (run :deadline-alone deadline (run :plain deadline {} opening scheduled 60000)
           seen scheduled (- 60000 elapsed))
      (run :same-instant base start (clock seen 60000) switched 60000))
    (let [src (test-source base)
          a (run :many-names src {} opening scheduled 60000)]
      (run :one-job src a seen switched 60000))
    ;; Both jobs become reviewable on this observation. Expiry is listed
    ;; before an early selection, even though its job originally came second.
    (let [both (-> base (str/replace "120000 " "30000 ")
                        (str/replace "\"independent\"" "\"other\"")
                        (str/replace "(data:vector \"test\")" "(data:vector \"other\" \"test\")"))
          a (run :other-first both {} opening ["test" "other"] 30000)]
      (run :combined both a (clock seen 30000) ["repair"] 60000))
    ;; The opening plan may use otherwise ordinary names. None may change
    ;; the lexical cells of the library, including the 'timed' local.
    (let [names (str (apply str (for [n '[room span split ids roles hints offer valid memory next
                                         cursor quiet fresh row active pending expired missed nearest]]
                                  (str "(define " n " 42)"))) base)
          a (run :shadows names {} opening scheduled 60000)]
      (run :shadow-wake names a seen switched 60000))
    (finally (iso/shutdown! pool) (shutdown-agents))))
