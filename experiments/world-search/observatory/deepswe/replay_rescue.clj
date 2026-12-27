;; Rebuild the three recorded decisions in fresh isolated workers. Read
;; private source and facts only. No shell, workspaces or provider.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as runtime]
         '[observatory.allocation-trace :as trace] '[observatory.trace :as t]
         '[observatory.isolate :as iso] '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))

(defn replay [prepared config folder case-name]
  (let [events (mapv parsed (str/split-lines (slurp (io/file folder "events.jsonl"))))
        orders (filterv #(= "order" (:kind %)) events)
        ledger (t/read-events (io/file folder "leases.jsonl"))
        final (trace/replay prepared ledger)
        pool (iso/pool 1 4)
        keys [:agenda :retained :trials :resample :restart :brief :alarm :outputs :rescue]]
    (assert (and (:sealed final) (empty? (:busy final)) (zero? (:remaining final))
                 (= (:initial config) (:source (first orders)))
                 (= ["goal" "architect"] (mapv :role (filter :source orders)))))
    (try
      (let [step
            (fn [{:keys [author armed failed] :as state}
                 {:keys [source decision] :as event}]
              (let [{:keys [status observations reentry]} decision]
                (if (= "exhausted" status)
                  (do (assert (zero? (:remaining decision))) state)
                  (let [entry (some? reentry)
                        base (if source
                               {:source (a/recorded-source (:library config) event)
                                :prior (:retained author)}
                               (:callback author))
                        sample (cond-> (assoc base :version (:turn observations) :observations observations
                                                  :allow-restart true :allow-rescue true)
                                 entry (dissoc :origin)
                                 entry (assoc :prior (:retained author)))
                        result (a/propose! prepared pool sample)]
                    (if entry
                      (assert (and (nil? source) failed (= armed reentry (:resume-at observations))))
                      (assert (and (not failed) (not (contains? observations :resume-at)))))
                    (case status
                      "invalid"
                      (do
                        (assert (and (:origin sample) (some? armed) (= armed (:recoverable decision))))
                        (if (= "late" case-name)
                          (assert (= (:error decision) (:error result)))
                          ;; These two fail the lease test after evaluation.
                          (assert (= ["missing"] (get-in result [:plan :credits]))))
                        (assoc state :failed true))
                      "scheduled"
                      (do
                        (assert (and (:continuation result) (= (:offer decision) (:plan result))
                                     (= (select-keys decision keys) (select-keys result keys)))
                                [case-name (:error result)])
                        {:author (runtime/next-author author sample result)
                         :armed (:rescue result) :count (+ (:count state) (if entry 1 0))}))))))]
        (assert (= 1 (:count (reduce step {:author {} :count 0} orders))))
        (println case-name "matched" (count orders) "orders and" (count ledger) "lease events")
        (flush))
      (finally (iso/shutdown! pool)))))

(let [[file root] *command-line-args*
      config (parsed (slurp file))
      prepared (a/prepare (search/prepare))]
  (try
    (doseq [arm ["prune" "peer" "late"]]
      (replay prepared config (io/file root arm) arm))
    (finally (shutdown-agents))))
