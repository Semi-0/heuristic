;; One occupied physical slot. The callback acknowledges cancellation only
;; after the test owner opens its gate. All grants come from the lease ledger.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])
(import '(java.util.concurrent CountDownLatch TimeUnit))
(defn read-data [p] (json/read-str (slurp p) :key-fn keyword))
(defn note! [path row]
  (spit path (str (json/write-str row) "\n") :append true)
  (println (dissoc row :reply))
  (flush))
(defn check! [config cases output mode]
  (let [base (search/prepare)
        policy (a/with-offer (a/prepare base) base (:offer (read-data config)))
        {:keys [board origin offer]} (:input (first (filter #(= "receipt" (:label %)) (read-data cases))))
        due (last (get-in board [:measurements :save-due-ms]))
        gate (CountDownLatch. 1)
        started (CountDownLatch. 1)
        cancelled (CountDownLatch. 1)
        worker (fn [{:keys [role]}]
                 (if (= role "architect") :reviewed
                   (do (.countDown started)
                       (try (.await gate)
                            (catch InterruptedException _
                              (.countDown cancelled)
                              (.await gate)))
                       :obsolete)))
        sample-source "(define accepted (data:vector))"
        engine (rt/open! policy {:roles (conj (get-in board [:roster :authors]) "architect")
                                 :capacity 1 :remaining 3
                                 :callback {:source sample-source :origin [origin]}} worker nil)
        saved (atom (assoc (:measurements board) :save-clock [1 (- due 20000) (+ due 40000) 0]))
        describe! (fn [id]
                    (let [r (rt/receive! engine 5000)]
                      (assert (= id (:request r)) (select-keys r [:status :request]))
                      (note! output (select-keys r [:status :request :value]))
                      r))
        step (fn [case at]
               (let [current (rt/observe! engine ["late" "architect"] [])
                     draining (set (:draining current))
                     running (mapv :role (remove (comp draining :request) (:busy current)))
                     ready (set (:ready current))
                     roster (assoc (:roster board) :ready (filterv ready ["late"])
                                   :running running :consultants (filterv ready ["architect"]))
                     facts (-> board
                               (assoc :turn (inc (:version current)) :roster roster
                                      :measurements @saved :calls-free (:remaining current)
                                      :ceiling 1 :provider-limit 1)
                               (assoc-in [:clock :elapsed-ms] at)
                               (assoc-in [:clock :remaining-ms] (- 7200000 at))
                               (cond-> (<= due at) (update :timeline conj {:id 2 :ms due :source "session" :kind "timer"})))
                     sample (rt/sample engine nil facts)
                     answer (a/proposal! policy (constantly {:plan offer :continuation true :resample true}) sample)
                     _ (assert (and (:plan answer) (:resample answer)) (:error answer))
                     decision (rt/submit! engine sample answer)
                     cols (into {} (filter #(str/starts-with? (name (key %)) "save-") (:brief answer)))
                     row (merge {:case case :at at :busy running :reply answer
                                 :before-draining (:draining current)
                                 :remaining (get-in decision [:board :remaining])
                                 :states (get-in answer [:brief :states])
                                 :clock (:save-clock cols)}
                                 (select-keys decision [:status :issued :cancel]))]
                 (note! output row)
                 (assert (= "scheduled" (:status decision)))
                 (assert (= due (last (:save-due-ms cols))))
                 (reset! saved cols)
                 row))]
    (try
      (let [open (step "grant" (- due 10000))
            id (get-in open [:issued 0 :request])]
        (assert (and (= ["late"] (mapv :role (:issued open))) (.await started 5 TimeUnit/SECONDS)))
        (assert (= 10000 (get-in open [:reply :plan :wake-ms])))
        (let [order (step "deadline" due)]
          (assert (and (= [id] (:cancel order)) (= "expired" (last (:states order)))
                       (empty? (:issued order)) (.await cancelled 5 TimeUnit/SECONDS))))
        (let [wait (step "settling" (+ due 1000))]
          (assert (and (= [id] (:before-draining wait)) (empty? (:issued wait)) (empty? (:cancel wait)))))
        (.countDown gate)
        (let [done (describe! id)]
          (assert (and (= "retired" (:status done)) (not (contains? done :value)))))
        (let [last (step "released" (+ due 2000))]
          (if (= "baseline" mode)
            (assert (empty? (:issued last)) "Baseline already grants the review")
            (do (assert (= ["architect"] (mapv :role (:issued last))))
                (assert (= :reviewed (:value (describe! (get-in last [:issued 0 :request])))))
                (let [after (step "answered" (+ due 3000))]
                  (assert (and (empty? (:issued after)) (nil? (get-in after [:reply :alarm]))
                               (= 1 (:remaining after)) (empty? (:busy @(:board engine))))))))))
      (finally (.countDown gate) (note! output (rt/close! engine))))))

(try (apply check! *command-line-args*) (finally (shutdown-agents)))
