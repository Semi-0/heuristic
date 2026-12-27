;; A barrier confirms that the parallel requests really run together.
;; The role strings are private to the test and absent from the policy.
(require '[clojure.java.io :as io] '[clojure.data.json :as json]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[observatory.allocation-trace :as ledger] '[observatory.trace :as trace]
         '[observatory.solve-port :as port] '[observatory.isolate :as iso]
         '[search.adapter :as search])
(def cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
(def roles ["request" "east" "south" "west" "report"])
(def source (str (:library cfg) "\n" (slurp (io/resource "observatory/fixtures/width.lain"))))

(defn run [prepared]
  (let [gates (fn [] (zipmap roles (repeatedly promise)))
        started (gates)
        release (gates)
        invoke (fn [{:keys [role]}]
                 (deliver (started role) true)
                 (deref (release role) 60000 :timeout))
        pool (iso/pool 1 4)
        tape (trace/journal nil nil)
        runtime (rt/open! prepared {:roles roles :capacity 4 :remaining 6} invoke tape)
        session {:rt runtime :query! #(:answer (iso/pooled-query! pool %))}
        live #(mapv :role (:busy @(:board runtime)))
        schedule (fn [i rows ready grants active]
                   (let [input {:ready ready :observations {:timeline rows
                                 :roster {:authors roles :goals roles :done [] :repair []}}}
                         result (port/schedule! session (cond-> input (zero? i) (assoc :source source)))]
                     (assert (= ["scheduled" grants active (- 4 (count active))]
                                [(:status result) (mapv :role (:issued result)) (live) (:idle result)]) result)
                     (assert (and (empty? (:cancel result)) (= (nth [nil true true true false] i) (:reused result))))
                     (assert (every? #(true? (deref (started %) 5000 false)) active))
                     (println :step i :started grants :live (live) :idle (:idle result) :warm (:reused result))
                     (flush)))
        finish (fn [role kind]
                 (deliver (release role) kind)
                 (let [r (rt/receive! runtime 5000)]
                   (assert (= ["accepted" role kind] ((juxt :status :role :value) r)) r)
                   (:value r)))
        initial [{:source "session" :kind "open" :id 1 :ms 0}]]
    (try
      (schedule 0 initial roles ["request"] ["request"])
      (let [split (conj initial {:source "request" :kind (finish "request" "signal-split") :id 2 :ms 1})]
        (schedule 1 split (subvec roles 1) ["east" "south" "west"] ["east" "south" "west"])
        (let [joined (conj split {:source "east" :kind (finish "east" "signal-join") :id 3 :ms 2})]
          (schedule 2 joined ["report"] [] ["south" "west"])
          (finish "south" "ok")
          (schedule 3 joined ["report"] [] ["west"])
          (finish "west" "ok")
          (schedule 4 joined ["report"] ["report"] ["report"])
          (finish "report" "ok")))
      (let [events @(:events tape)
            final (ledger/replay prepared events)]
        (assert (and (empty? (:busy final)) (= 1 (:remaining final))
                     (= 16 (count events)) (= 5 (count (filter #(= "accepted" (:action %)) events)))))
        (println "PASS five callbacks, five decisions and 16 replayed events"))
      (finally
        (doseq [p (vals release)] (deliver p :stop))
        (try (assert (= "closed" (:status (rt/close! runtime))))
             (finally (iso/shutdown! pool)))))))

(try (run (a/prepare (search/prepare))) (finally (shutdown-agents)))
