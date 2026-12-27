;; Rebuild worker-authored subgoals in the isolated evaluator, with a
;; shorter evaluator lifetime than the fixture. No effects or model calls.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as runtime] '[observatory.allocation-trace :as trace]
         '[observatory.trace :as t] '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))
(defn wire [x] (parsed (json/write-str x)))

(defn replay [prepared config folder]
  (let [events (mapv parsed (str/split-lines (slurp (io/file folder "events.jsonl"))))
        orders (filterv #(= "order" (:kind %)) events)
        ledger (t/read-events (io/file folder "leases.jsonl"))
        final (trace/replay prepared ledger)
        pool (iso/pool 1 4)
        rebuilt (atom [])]
    (assert (and (:sealed final) (empty? (:busy final)) (= 13 (:remaining final))
                 (= (:initial config) (:source (first orders)))
                 (= ["goal" "architect" "right"] (mapv :role (filter :source orders)))))
    (try
      (reduce
        (fn [author [i {:keys [source decision role] :as event}]]
          (let [observations (:observations decision)
                sample (assoc (if source
                                {:source (a/recorded-source (:library config) event) :prior (:retained author)}
                                (:callback author))
                              :version (:turn observations) :allow-restart true :observations observations)
                result (a/propose! prepared pool sample)
                keys [:agenda :retained :trials :resample :restart]]
            (assert (and (= "scheduled" (:status decision)) (= (:offer decision) (:plan result))
                         (:continuation result)
                         (= (select-keys decision keys) (wire (select-keys result keys))))
                    [role i (:error result)])
            (when (false? (:reused result)) (swap! rebuilt conj i))
            (println i role (:reused result) (get-in result [:agenda :open]) (get-in result [:plan :credits]))
            (flush)
            (runtime/next-author author sample result)))
        {} (map-indexed vector orders))
      (assert (= (vec (range 4 (count orders) 4)) @rebuilt))
      (println "Matched ledger and orders" (count ledger) (count orders) "rebuilt at" @rebuilt)
      (finally (iso/shutdown! pool)))))

(defn composition [prepared config]
  (let [pool (iso/pool 1 8)
        text (str (:author prepared) "\n" (:library config)
               "\n(define x (agenda:task \"x\" \"left\" (data:vector) \"Locate\"))
                (define y (agenda:task \"y\" \"right\" (data:vector) \"Check\"))
                (define z (agenda:task \"z\" \"tool\" (data:vector) \"Test\"))
                (define result (agenda:after x \"result\" \"tool\" \"Integrate\"))\n")
        evaluate (fn [expr]
                   (let [query {:plan (str text "(define plan (plan:repeat (network [b] " expr ")))")
                                :observations {:timeline [{:source "session" :kind "open" :ms 0 :id 1}]}}
                         reply (:answer (iso/pooled-query! pool query))]
                     (assert (not (:error reply)) (:error reply))
                     (:plan reply)))]
    (try
      (let [nested (evaluate "(goals:refine result \"result\" (goals:refine y \"y\" z))")]
        (assert (= ["x" "z" "y" "result"] (mapv :id nested)))
        (assert (= [nil "y" "result" nil] (mapv :parent nested)))
        (assert (= [[] ["x"] ["x" "z"] ["x" "z" "y"]] (mapv :needs nested))))
      (doseq [expr ["(goals:refine x \"missing\" y)" "(goals:refine x \"x\" (data:vector))"
                    "(goals:refine x \"x\" x)" "(goals:refine x \"x\" (agenda:both y y))"]]
        (assert (= :invalid (evaluate expr)) expr))
      (println "Nested parents, inherited prerequisites and four invalid refinements passed")
      (finally (iso/shutdown! pool)))))

(try
  (let [[config-file folder] *command-line-args*
        config (parsed (slurp config-file))
        prepared (a/prepare (search/prepare))]
    (composition prepared config)
    (replay prepared config folder))
  (finally (shutdown-agents)))
