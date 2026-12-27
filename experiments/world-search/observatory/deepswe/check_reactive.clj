;; Read an observed opening board, then vary only the public evidence and
;; resources. No grant, provider, or tool. Rebuild accepted Lain continuations.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as runtime]
         '[observatory.isolate :as iso] '[search.adapter :as search])
(let [[config history] *command-line-args*
      library (:library (json/read-str (slurp config) :key-fn keyword))
      events (map #(json/read-str % :key-fn keyword) (str/split-lines (slurp history)))
      b (get-in (second (filter #(= "order" (:kind %)) events)) [:decision :observations])
      add (fn [board source kind id]
            (update board :timeline #(vec (take-last 8 (conj % {:id id :kind kind :source source :ms 0})))))
      other (add b "tool" "signal-full" 2)
      fresh (add other "left" "signal-full" 3)
      failed (add fresh "right" "refutation" 4)
      expired (reduce #(add %1 "left" "timer" %2) failed (range 5 14))
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      src (str "(define full (plan:seen (data:record :source \"left\" :kind \"signal-full\")))"
               "(define first-plan (plan:attempt 1 (data:vector \"left\" \"tool\")))"
               "(define together (plan:attempt 2 (data:vector \"right\" \"tool\" \"late\")))"
               "(define plan (plan:handoff full (plan:always together) first-plan))")
      run (fn [label code author board credits]
            (let [sample (assoc (or (:callback author) {:source [library code]})
                                :version 1 :observations board)
                  r (a/propose! prepared pool sample)]
              (println label (select-keys r [:error :plan :resample]))
              (flush)
              (assert (and (:continuation r) (= credits (get-in r [:plan :credits]))) label)
              (runtime/next-author author sample r)))]
  (try
    (let [start (run :open src {} b ["left"])
          unchanged (run :wrong-worker src start other ["left"])
          switched (run :handoff src unchanged fresh ["right" "tool"])
          learned (run :backjump src switched failed ["tool" "late"])
          again (run :duplicate src learned failed ["tool" "late"])
          quiet (run :forgotten-row src again expired ["tool" "late"])
          prior (add b "left" "refutation" 2)
          advanced (run :before-handoff src start prior ["tool"])
          again-src (str/replace src "plan:always together" "network [rows board] together")]
      (assert (= start unchanged))
      (assert (= learned again quiet))
      (run :after-progress src advanced (add prior "left" "signal-full" 3) ["right" "tool"])
      (run :one-slot src unchanged (assoc fresh :capacity 1) ["right"])
      (run :seen-on-entry src (run :warm src {} fresh ["left"]) fresh ["left"])
      (run :nested again-src (run :other-open again-src {} b ["left"]) fresh ["right" "tool"]))
    (finally (iso/shutdown! pool) (shutdown-agents))))
