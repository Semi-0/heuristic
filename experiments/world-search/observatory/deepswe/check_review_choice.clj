;; Rebuild the public rejection decision without a host policy or solver.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [[package inputs output] *command-line-args*
      read-json #(json/read-str (slurp %) :key-fn keyword)
      {:keys [library]} (read-json package)
      {:keys [source reuse measurements opening failure] :as data} (read-json inputs)
      measured #(cond-> %1 %2 (assoc :measurements %2))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      results (atom [])
      check (fn [label code prior values history board expected]
              (let [t (System/nanoTime)
                    answer (a/propose! prepared pool
                             {:version (:turn board) :source [library code] :prior prior
                              :origin (mapv #(measured % values) history)
                              :observations (measured board values)})
                    elapsed (/ (- (System/nanoTime) t) 1e9)
                    credits (get-in answer [:plan :credits])]
                (println label credits (:trials answer) (mapv :op (:retained answer)) (:error answer))
                (flush)
                (swap! results conj (assoc (select-keys answer [:plan :resample :trials :retained :alarm])
                                          :label label :seconds elapsed))
                (assert (and (:continuation answer) (= credits expected)) answer)
                answer))
      solo ["late"] joint ["late" "architect"]
      case! (fn [label columns expected]
              (check label source nil columns [opening] failure expected))
      tie {:solo-pass [1] :joint-pass [1] :solo-proof [100] :joint-proof [100]
           :solo-wall [120] :joint-wall [120]}]
  (try
    (let [before (check :before source nil measurements [opening] (:first data) ["right"])
          hold (case! :observed measurements solo)
          ask (case! :faster (assoc tie :joint-proof [99] :joint-wall [500]) joint)
          a (:retained hold) b (:retained ask)
          idle (assoc-in failure [:roster :ready] ["right" "tool"])
          later (-> failure (update :turn inc) (update :remaining dec)
                    (update :refutations inc)
                    (update :timeline conj {:id 3 :source "late" :kind "refutation"
                                            :ms (get-in failure [:clock :elapsed-ms])}))]
      (assert (and (:resample before) (not (:trials before))
                   (= [[] ["architect"]] (:trials hold))
                   (= [["architect"] []] (:trials ask))
                   (= [:load] (mapv :op a)) (= [:load :rewrite] (mapv :op b))
                   (not (:alarm hold)) (:alarm ask)))
      (check :restored reuse a nil [opening] failure solo)
      (check :idle reuse a nil [opening] idle ["architect"])
      (check :backup source nil measurements [opening failure] later ["tool"])
      (check :single reuse b nil [opening] (assoc failure :capacity 1 :ceiling 1) solo)
      (check :restored-review reuse b nil [opening] failure joint)
      (case! :proof-tie (assoc tie :joint-wall [119]) joint)
      (case! :tie tie solo)
      (case! :fewer-proofs (assoc tie :joint-pass [0] :joint-proof [0] :joint-wall [1]) solo)
      (case! :more-proofs (assoc tie :solo-pass [0] :solo-proof [0]) joint)
      (case! :absent nil solo)
      (case! :partial {:solo-proof [10]} solo)
      (spit output (json/write-str @results))
      (println "PASS matched evidence, priority, conditional review, portable retention and backup"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
