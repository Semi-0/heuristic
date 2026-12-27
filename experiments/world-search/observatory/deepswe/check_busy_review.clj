;; Reorder a recorded failure relative to a controlled planner reply.
;; The installed isolated author, resampling port and Lain ledger are real.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[observatory.isolate :as iso] '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))
(defn save! [out row]
  (spit out (str (json/write-str row) "\n") :append true)
  (println (dissoc row :reply :sample))
  (flush))
(defn check! [file config output]
  (let [events (mapv decode (str/split-lines (slurp file)))
        [origin _ start failed] (map #(get-in % [:decision :observations])
                                     (filter #(= "order" (:kind %)) events))
        {:keys [library initial offer]} (decode (slurp config))
        compiler (search/prepare)
        policy (a/with-offer (a/prepare compiler) compiler offer)
        authors (get-in start [:roster :authors])
        actors (conj authors "architect")
        replies (zipmap actors (repeatedly #(java.util.concurrent.LinkedBlockingQueue.)))
        pool (iso/pool 1 8)
        runtime (rt/open! policy {:roles actors :capacity (:capacity start)
                                  :remaining (:remaining start)
                                  :callback {:source [library initial] :origin [origin]}}
                           (fn [{:keys [role]}] (.take (replies role))) nil)
        memory (atom (:measurements start))
        history (atom (:timeline start))
        send! (fn [id value]
                (.put (replies (second id)) value)
                (let [row (rt/receive! runtime 5000)]
                  (save! output (select-keys row [:status :request :value]))
                  (assert (= ["accepted" id value] ((juxt :status :request :value) row)))))
        project! (fn [label t]
                   (let [b (if (= label "return") start failed)
                         snapshot (rt/observe! runtime ["right" "architect"] [])
                         ready (set (:ready snapshot))
                         busy (mapv :role (:busy snapshot))
                         roster (assoc (:roster b) :ready (filterv ready ["right"])
                                       :running busy :consultants (filterv ready ["architect"]))
                         clock (assoc (:clock b) :elapsed-ms t :remaining-ms (- 7200000 t))
                         since (- t (get-in start [:clock :elapsed-ms]))
                         clock (if (some #{"architect"} busy)
                                 (assoc-in clock [:workers :architect] {:model-ms since}) clock)
                         facts (assoc b :clock clock :turn (inc (:version snapshot)) :roster roster
                                      :calls-free (:remaining snapshot) :measurements @memory
                                      :timeline @history)
                         sample (rt/sample runtime nil facts)
                         answer (a/propose! policy pool sample)
                         _ (assert (and (:plan answer) (:resample answer)) (:error answer))
                         decision (rt/submit! runtime sample answer)
                         saved (into {} (filter #(str/starts-with? (name (key %)) "save-") (:brief answer)))
                         row {:case label :at t :sample (:observations sample) :reply answer
                              :held (into {} (map (juxt :role :request) (get-in decision [:board :busy])))
                              :status (:status decision) :issued (mapv :role (:issued decision))
                              :cancel (:cancel decision) :remaining (get-in decision [:board :remaining])
                              :clock (:save-clock saved) :states (get-in answer [:brief :states])}]
                     (save! output row)
                     (assert (and (= "scheduled" (:status row)) (empty? (:cancel decision))))
                     (reset! memory saved)
                     row))]
    (try
      (let [begin (project! "return" (get-in start [:clock :elapsed-ms]))
            _ (assert (= ["architect" "right"] (:issued begin)))
            review (get-in begin [:held "architect"])
            _ (send! (get-in begin [:held "right"]) :submit)
            _ (reset! history (:timeline failed))
            _ (assert (= "refutation" (:kind (peek @history))))
            arrival (project! "rejection" (get-in failed [:clock :elapsed-ms]))
            wait (project! "pending" 47000)
            _ (assert (every? #(and (= review (get-in % [:held "architect"]))
                                    (= "paused" (get-in % [:states 1])) (empty? (:issued %)))
                              [arrival wait]))
            _ (send! review :yield)
            free (project! "yield" 50000)
            check (if (seq (:issued free)) free
                    (let [delay (get-in free [:reply :plan :wake-ms])]
                      (assert (and (:alarm (:reply free)) (pos? delay)))
                      (swap! history conj {:source "session" :kind "timer" :id 3 :ms (+ 50000 delay)})
                      (project! "timer" (+ 50000 delay))))
            _ (assert (= ["architect"] (:issued check)))
            _ (send! (get-in check [:held "architect"]) :focus)
            t (+ 1000 (:at check))
            _ (swap! history conj {:source "architect" :kind "signal-focus-right"
                                   :id (inc (:id (peek @history))) :ms t})
            change (project! "redirect" t)
            _ (assert (= ["right"] (:issued change)))
            stable (project! "repeat" (+ t 1000))]
        (assert (and (= "active" (get-in stable [:states 1])) (empty? (:issued stable))
                     (= (+ t 300000) (get-in stable [:reply :brief :save-due-ms 1]))))
        (send! (get-in change [:held "right"]) :next-step)
        (assert (empty? (:busy @(:board runtime)))))
      (finally (save! output (rt/close! runtime)) (iso/shutdown! pool)))))

(try (apply check! *command-line-args*) (finally (shutdown-agents)))
