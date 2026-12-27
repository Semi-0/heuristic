;; Compare two isolated authors through the normal schedule port using
;; local callbacks. No model or task runner. Arguments are installed("open")
;; JSON, optionally forward or reverse, and an optional private HTML path.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[clojure.string :as str]
         '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[observatory.allocation-trace :as ledger]
         '[observatory.isolate :as iso]
         '[observatory.site :as site]
         '[observatory.solve-port :as port]
         '[observatory.trace :as trace]
         '[search.adapter :as search])

(def config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
(def author (slurp (io/resource "observatory/fixtures/meeting_rules.lain")))
(def reference (str/replace author "(study:remember learn)" "learn"))
(assert (not= reference author))

(def roles ["calendar" "venue" "clock" "hall"])
(def conditions [1 1 1 0 0 1 0 1])
(def expected [["venue"] ["venue"] ["hall"] ["clock"] ["calendar"] ["venue"] [] ["hall"]])

(defn check-history []
  (let [pool (iso/pool 1 4)
        src "(define strategy:search true)
             (define seed (extend strategy:root
               (define-action \"ranking\" \"(strategy:instrument (network [n] (data:vector 0)))\")))
             (define changed (strategy:revise seed \"ranking\"
               \"(strategy:instrument (network [n] (data:vector (- n 1))))\"))
             (define duplicate (network [s name] (extend s (define-action \"ranking\" \"0\"))))
             (define get-rule (study:remember duplicate))
             (define score (network [s n]
               (data:get (strategy:trial s \"ranking\" n) :value)))"
        call (fn [expr] (:answer (iso/pooled-query! pool
                         {:plan (str src "\n(define accepted " expr ")") :observations {}})))]
    (try
      (let [found (call "(data:vector
                           (score (get-rule seed \"ranking\") 2)
                           (score (get-rule changed \"ranking\") 2)
                           (score (get-rule changed \"ranking\") 4)
                           (study:known? changed \"new-version\")
                           (study:known? seed \"study:run\"))")]
        (assert (= [[0] [1] [3] false false] (:plan found)) found))
      ;; The same deliberately invalid learner must be reached on a miss.
      (let [miss (call "(score (get-rule changed \"new-version\") 2)")]
        (assert (= "Invalid world action" (:error miss)) miss)
        (println "Revisions and new arguments preserved. A miss called the duplicate learner." (:error miss)))
      (finally (iso/shutdown! pool)))))

(defn inputs [i]
  (let [pair (if (odd? (quot i 2)) (subvec roles 2) (subvec roles 0 2))]
    {:ready (if (= i 6) ["hall"] pair)
     :observations {:focus (nth conditions i)
                    :roster {:authors pair :goals pair :repair [] :done []}
                    :timeline [{:kind "open" :source "session" :id 1 :ms 0}]}}))

(defn elapsed [start] (quot (- (System/nanoTime) start) 1000000))

;; Only this scripted check opts into showing source. Never enrich the
;; public ledger or feed measurements back into the author.
(defn replay-view [arm body events orders]
  (let [details (into {} (map (fn [{:keys [observations experiment]}]
                                [(:turn observations) experiment]) orders))
        turns (mapv :version (filter #(= "scheduled" (:action %)) events))
        label (if (= "reuse" arm) "Remember rules" "Repeat search")
        aliases (zipmap (:roles (first events)) roles)]
    (assert (= (count orders) (count details) (count turns)))
    (assert (= (set turns) (set (keys details))))
    {:name label
     :events (mapv (fn [{:keys [action version] :as event}]
                     (case action
                       "open" (assoc event :title label :scripted aliases)
                       "scheduled" (assoc event :experiment (assoc (details version) :source body))
                       event)) events)}))

(defn measure [prepared arm body]
  (let [start (System/nanoTime)
        pool (iso/pool 1 4)
        tape (trace/journal nil nil)
        runtime (rt/open! prepared {:roles roles :capacity 2 :remaining 8} :role tape)
        session {:rt runtime :query! #(:answer (iso/pooled-query! pool %))}
        source [(:library config) body]
        orders
        (try
          (mapv
            (fn [i]
              (let [now (System/nanoTime)
                    order (port/schedule! session (cond-> (inputs i) (zero? i) (assoc :source source)))
                    duration (/ (- (System/nanoTime) now) 1e6)
                    names (mapv :role (:issued order))
                    saved (:retained @(:author runtime))]
                (assert (= "scheduled" (:status order)) [arm i (:error order)])
                (assert (= (nth expected i) names (get-in order [:offer :credits])) order)
                (assert (= (- 2 (count names)) (:idle order)))
                (assert (= (nth [nil true false true false true true true] i) (:reused order)))
                (assert (= (when (#{1 3} i) 47) (:restart order)))
                (assert (= (contains? #{2 4 5 6 7} i) (boolean (:resample order))))
                (assert (= (if (< i 3) ["room-v1"] ["room-v1" "hour-v1"]) (mapv :name saved)))
                (assert (every? #(= :define (:op %)) saved))
                (doseq [role names]
                  (let [receipt (rt/receive! runtime 5000)]
                    (assert (= ["accepted" role] ((juxt :status :value) receipt)))))
                (assert (empty? (:busy @(:board runtime))))
                (println "order" arm i (elapsed now) names (:restart order) (:reused order)
                         (mapv :name saved) (:phases-ns order))
                (flush)
                (assoc (select-keys order [:status :issued :idle :remaining :offer :observations
                                           :retained :resample :restart :reused])
                       :experiment (merge (select-keys order [:reused :restart :phases-ns])
                                          {:duration duration
                                           :events (get-in order [:observations :timeline])
                                           :actions (mapv #(select-keys % [:op :name :source]) saved)}))))
            (range (count conditions)))
          (finally
            (try (assert (= "closed" (:status (rt/close! runtime))))
                 (finally (iso/shutdown! pool)))))
        wall (elapsed start)
        events @(:events tape)
        result (ledger/replay prepared events)]
    (assert (and (= 1 (:remaining result)) (empty? (:busy result))))
    (println "wall" arm wall "ms" (count events) "lease events")
    (flush)
    {:orders (mapv #(dissoc % :experiment) orders)
     :ledger (mapv #(dissoc % :ms) events)
     :view (replay-view arm body events orders)}))

(try
  (check-history)
  (let [prepared (a/prepare (search/prepare))
        arms [["reuse" author] ["repeat" reference]]
        order (case (second *command-line-args*) (nil "forward") arms "reverse" (reverse arms))
        outcomes (mapv (fn [[label source]] (measure prepared label source)) order)]
    (assert (apply = (map #(dissoc % :view) outcomes)))
    (when-let [path (nth *command-line-args* 2 nil)]
      (site/export! (io/file path) (mapv :view outcomes)))
    (println "Matched all orders, source histories, resets, readiness and replayed leases."))
  (finally (shutdown-agents)))
