;; Hold the author program and the observations fixed. Neither local names
;; nor a worker's unverified labels may supply a routing decision.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso] '[search.adapter :as search])
(let [[cfg history] (map #(json/read-str (slurp %) :key-fn keyword) *command-line-args*)
      prepared (a/prepare (search/prepare))
      role (nth history 1)
      initial (get-in role [:decision :observations])
      empty-board (get-in (nth history 2) [:decision :observations])
      first-fail (update empty-board :timeline conj {:source "left" :kind "refutation" :id 2 :ms 6000})
      second-fail (update first-fail :timeline conj {:source "right" :kind "pruned" :id 3 :ms 7000})
      pool (iso/pool 1 8)
      script (:source role)
      sample (fn [src obs origin]
               (a/propose! prepared pool {:source (str (:library cfg) "\n" src)
                                         :observations obs :origin origin :version 1}))
      check (fn [label src obs origin expected resample]
              (let [r (sample src obs origin)]
                (println label (select-keys r [:error :resample :plan]))
                (flush)
                (assert (and (:continuation r)
                             (= expected (get-in r [:plan :credits]))
                             (= resample (boolean (:resample r)))) r)))]
  (try
    (doseq [label ["next" "selected" "observed" "backup"]]
      (check label (str/replace script "next" label) empty-board [initial] ["left"] true))
    (check :claim script (assoc-in first-fail [:timeline 1 :kind] "signal-refutation")
           [initial] ["left"] true)
    (check :first script first-fail [initial] ["right"] false)
    (check :stale script first-fail [initial first-fail] ["right"] true)
    (check :second script second-fail [initial first-fail] ["tool"] false)
    (finally (iso/shutdown! pool)(shutdown-agents))))
