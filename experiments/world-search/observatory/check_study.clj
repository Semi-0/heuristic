;; Standalone, provider-free test. Pass the JSON from portfolio_source.installed("open").
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[clojure.string :as str]
         '[observatory.isolate :as iso]
         '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])
(defn resource [file] (slurp (io/resource (str "observatory/" file ".lain"))))
(def meeting (resource "fixtures/meeting"))
(def desks (resource "fixtures/desks"))
(def roles ["one-one" "one-two" "two-one" "two-two"])
(def board {:roster {:authors roles :goals roles :ready roles :running [] :repair [] :done [] :withdrawn []}
            :timeline [{:kind "open" :source "session" :id 1 :ms 0}]})
(def config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))

(defn isolated [pool source context]
  (let [result (iso/pooled-query! pool (assoc context :plan source))]
    (assert (contains? (:answer result) :plan) (:answer result))
    (:answer result)))

(defn laws [pool]
  ;; Loading finite search cannot reserve names in the default language.
  (let [normal "(define answer 6) (define finish 7) (define accepted (* answer finish))"
        language "(define strategy:search true)"]
    (assert (= 42 (:plan (isolated pool normal {}))))
    (let [check
          "(define question (data:record :value (data:record :choices (data:vector 1 2))))
           (define bad (network [order] (data:get (study:run ddb question order) :status)))
           (define result (network [xs cost] (data:record :status :completed :answers xs :tells cost)))
           (define a (result (data:vector 1 2) 3))
           (define b (result (data:vector 2 1) 2))
           (define wins (network [x y] (< (data:get x :tells) (data:get y :tells))))
           (define prefer (network [other] (study:prefer wins a other)))
           (define accepted (data:vector
             (bad (data:vector 1 1)) (bad (data:vector 0)) (bad (data:vector 1 2))
             (prefer b) (prefer a) (prefer (result (data:vector 1) 1))
             (prefer (result (data:vector 1 2 3) 1)) (prefer (data:put b :status :pending))
             (prefer (data:record :status :invalid))
             (study:equivalent? (result (data:vector) 0) (result (data:vector) 0))
             (study:prefer (network [x y] (> (data:get x :tells) (data:get y :tells))) a b)))"
          found (:plan (isolated pool (str language check) {}))]
      (assert (= [:invalid :invalid :invalid true false false false false false false false] found) found)
      (println "laws" found))
    (assert (= 42 (:plan (isolated pool (str ";; " language "\n" normal) {}))))
    (println "default scope intact before and after search")))

;; Project counts in a separate audit request. The live offer gets no
;; extra fields and the dispatch test never consumes the audit's answers.
(def summary
  "(define report
  (network [result]
    (data:select result (data:vector :answers :status :tells :recoveries :pruned :jumps :resolutions))))
(define accepted (data:record :a (report baseline) :b (report alternative)
                              :before original :after (ordering retain-strategy) :promote promote))")

(defn witnesses [focus]
  (vec (for [hour [1 2] room [1 2] :when (= 2 (nth [hour room] focus))] [hour room])))

(defn audit [pool]
  (reduce
    (fn [{:keys [before prior history]} focus]
      (let [start (System/nanoTime)
            {:keys [plan retained]} (isolated pool (str meeting "\n" summary)
                                      {:prior prior :observations {:focus focus}})
            {:keys [a b after promote]} plan
            expected (witnesses focus)
            faster [focus (- 1 focus)]
            swap? (not= before faster)]
        (assert (= before (:before plan)))
        (assert (= swap? promote))
        (assert (= faster after))
        (doseq [[order r] [[before a] [(vec (reverse before)) b]]]
          (assert (= [:completed expected 1 0] ((juxt :status :answers :recoveries :resolutions) r)))
          (assert (= (if (= order faster) [4 1 0] [5 0 1]) ((juxt :tells :jumps :pruned) r))))
        (assert (= (if promote (conj (or (some->> prior (mapv :op)) [:load]) :rewrite)
                         (mapv :op prior))
                   (mapv :op retained)))
        (when-not swap? (assert (= prior retained)))
        (println "study" focus plan :actions (mapv :op retained)
                 :ms (quot (- (System/nanoTime) start) 1000000))
        (flush)
        {:before after :prior retained :history (conj history retained)}))
    {:before [0 1] :history []} [1 1 0]))

(defn check-resume [prepared pool wake]
  ;; Feed the same captured policy a synthetic occupied board, both in
  ;; place and in a new evaluator. Neither proposal spends a credit.
  (let [occupied (update wake :observations
                   #(-> % (assoc :capacity 2 :busy 1)
                        (assoc-in [:roster :ready] (subvec roles 1))
                        (assoc-in [:roster :running] ["one-one"])))
        cold (iso/pool 0 1)]
    (try
      (doseq [[evaluator hit] [[pool true] [cold false]]]
        (let [result (a/propose! prepared evaluator occupied)]
          (assert (= hit (:reused result)) result)
          (assert (:resample result))
          (assert (= {:team ["one-one" "one-two"] :credits ["one-two"]
                      :feedback-first true :wake-ms 30000}
                     (:plan result)) result)
          (println "occupied" :reused hit (:plan result) :phases-ns (:phases-ns result))))
      (finally (iso/shutdown! cold)))))

(defn dispatch [prepared pool history]
  (let [source [(:library config) (str meeting "\n" desks)]
        runtime (rt/open! prepared {:roles roles :capacity 3 :remaining 6} :role nil)
        names (zipmap (for [h [1 2] r [1 2]] [h r]) roles)]
    (try
      (doseq [[focus expected remaining] (map vector [1 1 0] history [4 2 0])]
        (rt/observe! runtime roles [])
        (let [start (System/nanoTime)
              sample (rt/sample runtime source (assoc board :focus focus))
              reply (a/propose! prepared pool sample)
              workers (mapv names (witnesses focus))
              previous @(:author runtime)]
          (assert (= workers (get-in reply [:plan :credits])) reply)
          (assert (= workers (get-in reply [:plan :team])))
          (assert (true? (get-in reply [:plan :feedback-first])))
          (assert (= expected (:retained reply)))
          (assert (:continuation reply))
          (assert (= "stale" (:status (rt/submit! runtime sample (update reply :version inc)))))
          (assert (= previous @(:author runtime)))
          (let [order (rt/submit! runtime sample reply)]
            (assert (= ["scheduled" 1 workers]
                       [(:status order) (:idle order) (mapv :role (:issued order))]))
            (assert (= expected (:retained @(:author runtime))))
            (let [arrivals (mapv (fn [_] (rt/receive! runtime 5000)) workers)]
              (assert (every? #(= "accepted" (:status %)) arrivals))
              (assert (= (set workers) (set (map :value arrivals)))))
            (assert (empty? (:busy @(:board runtime))))
            (assert (= remaining (:remaining @(:board runtime))))
            (println "dispatch" focus workers :idle (:idle order) :remaining remaining
                     :ms (quot (- (System/nanoTime) start) 1000000)
                     :phases-ns (:phases-ns reply))
            (flush)
            ;; Ask the same live policy how it would react to a single
            ;; available worker. A read-only proposal spends no credits.
            (when (= 4 remaining)
              (let [available [(last roles)]
                    facts (assoc-in (assoc board :focus focus) [:roster :ready] available)
                    _ (rt/observe! runtime available [])
                    wake (rt/sample runtime nil facts)
                    result (a/propose! prepared pool wake)]
                (assert (and (:reused result) (:resample result)
                             (= available (get-in result [:plan :credits]))) result)
                (check-resume prepared pool wake)
                (assert (= remaining (:remaining @(:board runtime))))
                (println "wake" available :phases-ns (:phases-ns result)))))))
      (finally (rt/close! runtime)))))

(defn invalid-teams [prepared pool]
  ;; For room 2, the two names settle only after both searches complete.
  (doseq [body ["(define plan (plan:team (data:vector \"one-one\" \"one-one\")))"
                "(define plan (plan:team (data:vector \"unknown\")))"
                (str meeting "\n" (str/replace desks "one-two" "two-two"))
                (str meeting "\n" (str/replace desks "one-two" "unknown"))]]
    (let [source [(:library config) body]
          answer (a/propose! prepared pool {:source source :version 0
                    :observations (assoc board :focus 1 :capacity 3 :remaining 6 :busy 0)})]
      (assert (= "Invalid allocation offer" (:error answer)) answer)))
  (println "duplicate and unknown teams rejected for literal and search-derived names"))

(defn handoff [prepared pool]
  (let [source [(:library config) (str meeting "\n" (resource "fixtures/meeting_handoff"))]
        experts ["calendar" "venue"]
        base (assoc board :capacity 1 :busy 0 :remaining 6
                   :roster (assoc (:roster board) :ready experts :authors experts :goals experts))
        event (fn [b who kind] (update b :timeline conj {:id 2 :ms 40 :source who :kind kind}))
        offer (fn [obs origin expected resample cold?]
                (let [r (a/propose! prepared pool {:source source :version 1
                                                   :observations obs :origin origin})]
                  (println "specialists" (:focus obs) (count origin) (:reused r)
                           (or (:error r) (get-in r [:plan :credits])) (:resample r))
                  (flush)
                  (assert (and (:continuation r)
                               (or (nil? origin) (= (not cold?) (:reused r)))
                               (= [expected] (get-in r [:plan :credits]))
                               (= resample (boolean (:resample r)))) r)))]
    ;; Four uses per child rebuild the first policy after transfer (call 5)
    ;; and the second policy just before transfer (call 9).
    (doseq [focus [1 0]]
      (let [initial (assoc base :focus focus)
            first-role (nth experts focus)
            second-role (nth experts (- 1 focus))
            reject (event initial first-role "refutation")]
        (offer initial nil first-role false false)
        (offer (event initial second-role "refutation") [initial] first-role true false)
        (offer (event initial first-role "signal-refutation") [initial] first-role true false)
        (offer reject [initial] second-role false (= focus 0))
        (offer reject [initial reject] second-role true (= focus 1))))))

(let [start (System/nanoTime)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 3)]
  (try
    (laws pool)
    ;; Three uses per child force cold starts before audit and dispatch.
    (let [history (:history (audit pool))]
      (dispatch prepared pool history))
    (invalid-teams prepared pool)
    (let [routes (iso/pool 1 4)]
      (try (handoff prepared routes)
           (finally (iso/shutdown! routes))))
    (println "PASS" :elapsed-ms (quot (- (System/nanoTime) start) 1000000))
    (finally (iso/shutdown! pool) (shutdown-agents))))
