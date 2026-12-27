;; Rebuild the public rejection decision with fewer slots or credits.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [[package events] *command-line-args*
      read-json #(json/read-str % :key-fn keyword)
      {:keys [library]} (read-json (slurp package))
      orders (with-open [r (clojure.java.io/reader events)]
               (into [] (comp (map read-json) (filter #(= "order" (:kind %)))) (line-seq r)))
      [opening work reject] (map #(get-in % [:decision :observations]) (rest orders))
      code (:source (second orders))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      check (fn [label origin b roles]
              (let [answer (a/propose! prepared pool
                             {:version (:turn b) :source [library code] :origin origin :observations b})
                    credits (get-in answer [:plan :credits])]
                (println label credits (:alarm answer) (:error answer))
                (flush)
                (assert (and (:continuation answer) (= credits roles)) answer)
                answer))]
  (try
    (assert (and (= 0 (:refutations work)) (= 1 (:refutations reject))))
    (let [from [opening]
          before (check :before from work ["right"])
          joint (check :joint from reject ["late" "architect"])
          single (check :single from (assoc reject :capacity 1 :ceiling 1) ["late"])
          grant (check :last-grant from (assoc reject :remaining 1) ["late"])
          call (check :last-call from (assoc reject :calls-free 1) ["late"])
          pending (-> reject (update :turn inc) (update :remaining - 2)
                      (assoc :busy 1) (assoc-in [:roster :running] ["architect"])
                      (assoc-in [:roster :consultants] []))
          rejected (-> pending (update :refutations inc)
                       (update :timeline conj {:id 3 :source "late" :kind "refutation"
                                               :ms (get-in pending [:clock :elapsed-ms])}))
          backup (check :while-reviewing [opening reject] rejected ["tool"])]
      (assert (and (:resample before) (:alarm joint)
                   (not-any? :alarm [single grant call])
                   (= #{"architect" "tool"} (set (get-in backup [:plan :team])))))
      (println "PASS original opening, concurrent handoff, three budget limits and independent backjump"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
