;; Real isolated declaration, with fixed replies and a sampled virtual clock.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[observatory.isolate :as iso] '[search.adapter :as search])

(defn decode [path] (json/read-str (slurp path) :key-fn keyword))
(defn write! [path row]
  (spit path (str (json/write-str row) "\n") :append true)
  (println (dissoc row :reply))
  (flush))
(defn check! [config cases program output]
  (let [{:keys [library offer]} (decode config)
        source (slurp program)
        board (dissoc (get-in (second (decode cases)) [:input :board]) :measurements)
        authors (get-in board [:roster :authors])
        actors (conj authors "architect")
        replies (zipmap actors (repeatedly #(java.util.concurrent.LinkedBlockingQueue.)))
        library-base (search/prepare)
        policy (a/with-offer (a/prepare library-base) library-base offer)
        pool (iso/pool 1 8)
        runtime (rt/open! policy {:roles actors :capacity 3 :remaining 8}
                            (fn [{:keys [role]}] (.take (replies role))) nil)
        timeline (atom [{:id 1 :source "session" :kind "open" :ms 0}])
        memory (atom {})
        receive (fn [id value]
                  (when value (.put (replies (second id)) value))
                  (let [row (rt/receive! runtime 5000)]
                    (write! output (select-keys row [:request :status :value]))
                    (assert (= [id (if value "accepted" "retired") value]
                               [(:request row) (:status row) (:value row)]))))
        step (fn [t role kind]
               (when kind (swap! timeline conj {:id (inc (count @timeline)) :source role :ms t :kind kind}))
               (let [snapshot (rt/observe! runtime actors [])
                     ready (set (:ready snapshot))
                     busy (mapv :role (remove (comp (set (:draining snapshot)) :request) (:busy snapshot)))
                     roster (assoc (:roster board) :ready (filterv ready authors)
                                   :consultants (filterv ready ["architect"]) :running busy)
                     facts (assoc (merge board @memory) :turn (inc (:version snapshot)) :roster roster
                                  :ceiling 3 :provider-limit 3 :calls-free (:remaining snapshot)
                                  :timeline @timeline :clock {:elapsed-ms t :remaining-ms (- 2400000 t)
                                      :workers (zipmap (map keyword actors) (repeat {}))})
                     sample (rt/sample runtime (when (zero? t) [library source]) facts)
                     answer (a/propose! policy pool sample)
                     _ (assert (and (:plan answer) (:continuation answer)) (:error answer))
                     decision (rt/submit! runtime sample answer)
                     cols (into {} (filter #(str/starts-with? (name (key %)) "save-") (:brief answer)))
                     width (apply max (map count (vals cols)))
                     id-map (into {} (map (juxt :role :request) (:busy (:board decision))))
                     row {:at t :reply answer :held id-map :status (:status decision)
                          :issued (mapv :role (:issued decision)) :cancel (:cancel decision)
                          :remaining (get-in decision [:board :remaining])
                          :states (get-in answer [:brief :states])
                          :clock (:save-clock cols) :deadlines (:save-due-ms cols)}]
                 (write! output row)
                 (assert (= "scheduled" (:status row)))
                 (reset! memory {:measurements (update-vals cols #(into % (repeat (- width (count %)) 0)))})
                 row))]
    (try
      (let [initial (step 0 nil nil)
            _ (assert (= ["left" "right"] (:issued initial)))
            left (get-in initial [:held "left"])
            right (get-in initial [:held "right"])
            first-review (step 60000 "session" "timer")
            _ (assert (= ["architect"] (:issued first-review)))
            reviewer (get-in first-review [:held "architect"])
            expired (step 90000 "session" "timer")
            _ (assert (and (= [left] (:cancel expired)) (empty? (:issued expired))
                           (= reviewer (get-in expired [:held "architect"]))))
            _ (receive left nil)
            waiting (step 91000 nil nil)
            _ (assert (and (empty? (:issued waiting)) (= reviewer (get-in waiting [:held "architect"]))))
            _ (receive reviewer :yield)
            observed (step 92000 "architect" "yield")
            _ (assert (= ["architect"] (:issued observed)) "Expiry lost while reviewer was running")
            _ (receive (get-in observed [:held "architect"]) :switch)
            switched (step 93000 "architect" "signal-switch")
            _ (assert (= ["late"] (:issued switched)))
            late (get-in switched [:held "late"])
            again (step 94000 nil nil)]
        (assert (every? #(= right (get-in % [:held "right"])) [first-review expired waiting observed switched again]))
        (assert (= ["stopped" "active" "active"] (:states switched) (:states again)))
        (assert (= [90000 900000 393000] (:deadlines switched) (:deadlines again)))
        (assert (and (empty? (:issued again)) (= 3 (:remaining again))))
        (receive right :independent)
        (receive late :alternative)
        (assert (empty? (:busy @(:board runtime)))))
      (finally (write! output (rt/close! runtime)) (iso/shutdown! pool)))))

(try (apply check! *command-line-args*) (finally (shutdown-agents)))
