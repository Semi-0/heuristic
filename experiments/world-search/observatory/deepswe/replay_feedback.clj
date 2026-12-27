;; Compare the incumbent continuation and an adopted review on a recorded
;; decision. This is observation only. No proposal reaches a grant ledger.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))
(defn portable [x] (decode (json/write-str x)))
(defn sample [declaration observations]
  (assoc declaration :observations observations :version (:turn observations) :allow-restart true))

(defn advance [library author {:keys [source decision] :as event}]
  ;; Consume the recorded accepted path up to (but excluding) the revision.
  ;; The runtime, including its restart and resampling semantics, owns history.
  (let [decl (if source {:source (a/recorded-source library event) :prior (:retained author)}
                 (:callback author))]
    (assert (and (:source decl) (= "scheduled" (:status decision)) (nil? (:reentry decision))))
    (rt/next-author author (sample decl (:observations decision)) (assoc decision :continuation true))))

(defn compare-review [query {:keys [name library orders direct]}]
  (let [target (peek orders)
        {:keys [offer observations status]} (:decision target)
        author (reduce (partial advance library) {} (pop orders))
        old (:callback author)
        ready (get-in observations [:roster :ready])
        restricted (filterv (set direct) ready)
        current (assoc-in observations [:roster :ready] restricted)
        incumbent (query old current)
        expanded (if (= ready restricted) incumbent (query old observations))
        revised (query {:source (a/recorded-source library target) :prior (:retained author)} observations)]
    (assert (and (= "architect" (:role target)) (:source target) (= status "scheduled")
                 (= [] (get-in observations [:roster :repair]))
                 (= offer (:plan revised))) [name offer revised])
    {:name name :turn (:turn observations)
     :direct-ready restricted :revision-ready ready
     :incumbent incumbent :expanded expanded :replacement revised}))

(defn retired-review [query {:keys [library orders proposal]}]
  ;; The real reply came after proof. Only evaluate its proposed worker
  ;; order at the original invitation and on a hypothetical second failure.
  (let [event (peek orders)
        author (reduce (partial advance library) {} (pop orders))
        base (get-in event [:decision :observations])
        split (fn [decl]
                (let [answer (query decl base)
                      after (:callback (rt/next-author {} (sample decl base) answer))
                      [worker] (get-in answer [:plan :credits])
                      last-row (peek (:timeline base))
                      later (-> base (update :turn inc) (update :remaining dec)
                                (update :refutations inc)
                                (update :timeline conj {:id (inc (:id last-row)) :kind "refutation"
                                                        :source worker :ms (get-in base [:clock :elapsed-ms])}))]
                  (assert (and (string? worker) (= "refutation" (:kind last-row))))
                  [answer (query after later)]))
        old (split (:callback author))
        new (split {:source [library proposal]})]
    (assert (= (get-in event [:decision :offer]) (:plan (first old))))
    {:handoff old :retired new}))

(let [[input output] *command-line-args*
      {:keys [changes retired]} (decode (slurp input))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      query (fn [decl board]
              (let [reply (a/propose! prepared pool (sample decl board))]
                (assert (and (:continuation reply) (:plan reply)) (select-keys reply [:error :version]))
                (portable (select-keys reply [:plan :brief :resample :alarm :restart :retained
                                              :continuation]))))]
  (try
    (let [observed (mapv (fn [row]
                           (let [diff (compare-review query row)]
                             (println (:name row) (mapv #(get-in diff [% :plan :credits])
                                                        [:incumbent :expanded :replacement]))
                             (flush)
                             diff)) changes)
          control (when retired (retired-review query retired))]
      (spit output (json/write-str {:changes observed :retired control}))
      (when control
        (println "retired" (mapv #(mapv (comp :credits :plan) (% control)) [:handoff :retired]))))
    (finally (iso/shutdown! pool) (shutdown-agents))))
