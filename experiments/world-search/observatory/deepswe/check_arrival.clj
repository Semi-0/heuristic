;; Feed recorded grant samples through the isolated opening and its continuation.
;; Reuse the actual isolated answer to test changes to the live board alone.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[observatory.allocation-runtime :as runtime]
         '[search.adapter :as search])

(let [[input output] *command-line-args*
      {:keys [library offer initial runs]} (json/read-str (slurp input) :key-fn keyword)
      compiler (search/prepare)
      prep (a/with-offer (a/prepare compiler) compiler offer)
      workers (iso/pool 1 8)
      recorded (atom nil)
      run (fn [sample]
            (a/proposal! prep (fn [q] (reset! recorded (:answer (iso/pooled-query! workers q)))) sample))
      report (fn [label response]
               (let [record (assoc (select-keys response [:brief :outputs :plan :error :alarm :await-idle])
                                   :case label)]
                 (spit output (str (json/write-str record) "\n") :append true)
                 (println label (:plan response) (get-in response [:brief :save-clock]))
                 (flush)
                 (assert (and (:continuation response) (:plan response)) (:error response))))]
  (try
    (doseq [{:keys [label boards controls]} runs]
      (let [[sample answer]
            (reduce
              (fn [[_ _ author] b]
                (let [sample (assoc (or (:callback author) {:source [library initial]})
                              :observations b :version (:turn b) :allow-restart true)
                      result (run sample)]
                  (report (str label "-" (:turn b)) result)
                  [sample @recorded (runtime/next-author author sample result)]))
              [nil nil {}] boards)]
        (assert (true? (get-in answer [:plan :brief :watch-direct])))
        (doseq [{:keys [name board]} controls]
          (report name (a/proposal! prep (constantly answer)
                          (assoc sample :observations board :version (:turn board)))))))
    (finally
      (iso/shutdown! workers)
      (shutdown-agents))))
