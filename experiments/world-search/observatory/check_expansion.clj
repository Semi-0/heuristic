;; Offline example. Pass installed("open") JSON, a private output directory
;; and optionally "packing", "layout" or "dispatch". No task/model calls.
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
(def out (second *command-line-args*))
(defn fixture [name] (slurp (io/resource (str "observatory/fixtures/" name ".lain"))))
(defn ms [start] (/ (- (System/nanoTime) start) 1e6))
(defn save! [label data]
  (spit (io/file out (str label ".json")) (json/write-str data))
  (println "verified" label)
  (flush))

(defn inspect! [pool label source & [context]]
  (let [start (System/nanoTime)
        answer (:answer (iso/pooled-query! pool (assoc context :plan source)))
        elapsed (ms start)]
    (println label elapsed "ms" (:error answer))
    (flush)
    (assert (contains? answer :plan) answer)
    (assoc (select-keys answer [:plan :retained]) :ms elapsed)))

(defn check-answers! [found expected]
  (assert (= (if (seq expected) :completed :unsatisfiable) (:status found)) found)
  (assert (= (count expected) (count (:answers found))) found)
  (assert (= (set expected) (set (:answers found))) found))

(def pack (fixture "packing"))
(def inputs (first (str/split pack #"\(define a ")))
(def edits "(define accepted (data:vector (describe a) (describe b) (describe c)
  (describe sibling) (describe narrow) (describe empty-width) (describe reopened) (describe unchanged)))")
;; Independent ordinary DDB solves. A new search never sees an earlier
;; continuation, even on a sibling with exactly the same solutions.
(def cold
  "(define fresh (network [xs ys order]
     (let-cell [problem refs choices result]
       (define problem (data:get sample :value))
       (define refs (data:get problem :outputs))
       (define choices (data:vector (domain (data:first refs) xs) (domain (data:peek refs) ys)))
       (define result (study:run ddb (data:put sample :value (data:put problem :choices choices)) order))
       (data:select result (data:vector :answers :status :tells :recoveries :pruned)))))
   (define two (data:vector 1 2))
   (define three (data:vector 1 2 3))
   (define accepted (data:vector (fresh two two original) (fresh three two reverse-order)
     (fresh three three original) (fresh two three original) (fresh (data:vector) three original)))")

(def boundaries
  "(define s (study:explore sample original))
   (define problem (data:get sample :value))
   (define xs (data:get problem :choices))
   (define refs (data:get problem :outputs))
   (define bad (network [p] (study:explore (data:put sample :value p) original)))
   (define modify (data:get s :replace))
   (define accepted (data:vector
     (study:explore sample (data:vector 1 1))
     (bad (data:put problem :outputs (data:take refs 1)))
     (bad (data:put problem :outputs (data:values refs reverse-order)))
     (bad (data:put problem :outputs (data:vector (data:first refs) (data:first refs))
                            :choices (data:vector (data:first xs) (data:first xs))))
     (modify 2 (data:vector 1) original)
     (modify 0 (data:vector 1 1) original)
     (modify 0 (data:vector 1) (data:vector 1))
     (describe (study:explore (strategy:trial packing \"fit\" 4) original))))")

(defn check-packing! [pool]
  (let [hot (inspect! pool "edits" (str pack "\n" edits))
        fresh (inspect! pool "independent" (str inputs cold))
        invalid (inspect! pool "boundaries" (str inputs boundaries))
        shapes [[2 2] [3 2] [3 3] [2 3] [0 3]]
        expected (mapv (fn [[x y]] (for [i (range 1 (inc x)) j (range 1 (inc y))
                                          :when (= 6 (* i j))] [i j])) shapes)
        indices [0 1 2 3 3 4 2 2]
        results (:plan hot)]
    (assert (= 5 (count (:plan fresh))))
    (assert (= 8 (count results) (count (:plan invalid))))
    (doseq [[want found] (map vector expected (:plan fresh))] (check-answers! found want))
    (doseq [[i result] (map vector indices results)]
      (check-answers! result (expected i))
      (check-answers! result (:answers (get-in fresh [:plan i]))))
    (assert (= [0 0 1 0 1 0 0 2] (mapv :retained results)))
    (assert (= [6 4 6 4 0 0 5 0] (mapv :tells results)))
    (assert (= [4 5 7 5 7 7 7 7] (mapv :conflicts results)))
    (assert (= 3 (:resolutions (first results))))
    (assert (= [7 0] ((juxt :pruned :recoveries) (results 6))))
    (assert (= (repeat 7 {:status :invalid}) (butlast (:plan invalid))))
    (check-answers! (last (:plan invalid)) [[2 2]])
    (save! "packing" {:edits hot :fresh fresh :indices indices :boundaries invalid})))

(def layout (fixture "expand_layout"))
(def audit "(define describe (network [s] (data:without s (data:vector :replace))))
(define accepted (data:vector original winner promote (describe seed) (describe chosen) (describe other)))")
(def roles ["width" "height"])
(def conditions [1 1 0])
(defn check-layout! [pool]
  (let [runs
        (reduce
          (fn [history focus]
            (let [prior (:retained (peek history))
                  result (inspect! pool "layout" (str layout "\n" audit)
                                   {:prior prior :observations {:focus focus}})
                  [before after changed seed chosen other] (:plan result)
                  pairs (fn [n] (for [i (range 1 (inc n))] (assoc [i i] focus 2)))]
              (assert (= before (or (get-in (peek history) [:plan 1]) [0 1])))
              (assert (= [focus (- 1 focus)] after))
              (assert (= (not= before after) changed))
              (check-answers! seed (pairs 2))
              (doseq [r [chosen other]]
                (check-answers! r (pairs 4))
                (assert (= [2 0 1] ((juxt :retained :recoveries :conflicts) r))))
              (assert (= [3 1 4 2] [(:tells chosen) (:pruned chosen) (:tells other) (:pruned other)]))
              (assert (= (cond-> (or (some->> prior (mapv :op)) [:load]) changed (conj :rewrite))
                         (mapv :op (:retained result))))
              (when-not changed (assert (= prior (:retained result))))
              (conj history result))) [] conditions)]
    (save! "layout" runs)))

(defn dispatch! [prepared pool]
  (let [start (System/nanoTime)
        body (str layout "\n" (fixture "layout_dispatch"))
        tape (trace/journal nil nil)
        runtime (rt/open! prepared {:roles roles :capacity 2 :remaining 3} :role tape)
        session {:rt runtime :query! #(:answer (iso/pooled-query! pool %))}
        orders
        (try
          (mapv
            (fn [i focus]
              (let [prior (:retained @(:author runtime))
                    begin (System/nanoTime)
                    order (port/schedule! session
                            {:source [(:library config) body] :ready roles
                             :observations {:focus focus
                               :roster {:authors roles :goals roles :repair [] :done []}
                               :timeline [{:kind "open" :source "session" :id 1 :ms 0}]}})
                    duration (ms begin)
                    saved (:retained @(:author runtime))
                    role (roles focus)]
                (println "order" i duration (:status order) (:error order) (:brief order))
                (flush)
                (assert (= "scheduled" (:status order)) (select-keys order [:error :status]))
                (assert (= [role] (mapv :role (:issued order)) (get-in order [:offer :credits])))
                (assert (= 1 (:idle order)))
                (assert (= {:order [focus (- 1 focus)] :changed (not= i 1) :kept-answers 2
                            :solutions 4 :chosen-tells 3 :pruned 1 :other-tells 4} (:brief order)))
                (assert (= (nth [[:load :rewrite] [:load :rewrite] [:load :rewrite :rewrite]] i)
                           (mapv :op saved)))
                (when (= i 1) (assert (= prior saved)))
                (assert (= ["accepted" role] ((juxt :status :value) (rt/receive! runtime 5000))))
                (assert (empty? (:busy @(:board runtime))))
                {:turn (get-in order [:observations :turn]) :role role
                 :experiment {:duration duration :phases-ns (:phases-ns order)
                              :brief (:brief order) :actions saved
                              :events (get-in order [:observations :timeline])}}))
            (range) conditions)
          (finally (assert (= "closed" (:status (rt/close! runtime))))))
        events @(:events tape)
        result (ledger/replay prepared events)
        details (into {} (map (juxt :turn :experiment) orders))
        versions (mapv :version (filter #(= "scheduled" (:action %)) events))
        wall (ms start)]
    (assert (and (zero? (:remaining result)) (empty? (:busy result))))
    (assert (= versions (mapv :turn orders)))
    (save! "dispatch" {:orders orders :wall-ms wall :events events})
    ;; Only explicitly scripted replays expose source and advisory data.
    (site/export! (io/file out "replay.html")
      [{:name "Layout search"
        :events (mapv (fn [{:keys [action version] :as event}]
                        (case action
                          "open" (assoc event :title "Layout search" :scripted (zipmap (:roles event) roles))
                          "scheduled" (assoc event :experiment (assoc (details version) :source body))
                          event)) events)}])
    (println "replayed" (count events) "lease events in" wall "ms including dispatch")))

(try
  (let [mode (nth *command-line-args* 2 "all")
        run (fn [label f]
              (when (#{"all" label} mode)
                (let [pool (iso/pool 1 2)]
                  (try (f pool) (finally (iso/shutdown! pool))))))]
    (assert (#{"packing" "layout" "dispatch" "all"} mode))
    (run "packing" check-packing!)
    (run "layout" check-layout!)
    (run "dispatch" #(dispatch! (a/prepare (search/prepare)) %)))
  (finally (shutdown-agents)))
