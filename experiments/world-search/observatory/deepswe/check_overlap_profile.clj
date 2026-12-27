;; Query only. Use real observations from the controlled run. Compare
;; submitted offers, without replaying any inference, actions or grants.
(require '[clojure.data.json :as json]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[search.adapter :as search])

(let [[input output] *command-line-args*
      {:keys [library offer cases]} (json/read-str (slurp input) :key-fn keyword)
      compiler (search/prepare)
      prepared (a/with-offer (a/prepare compiler) compiler offer)
      pool (iso/pool 1 8)]
  (try
    (reduce
      (fn [author {:keys [source board expect]}]
        (let [sample (assoc (if source {:source [library source] :prior (:retained author)}
                              (:callback author))
                            :observations board :version (:turn board) :allow-restart true)
              response (a/propose! prepared pool sample)
              actual (assoc (select-keys response [:brief :alarm :from-sample :await-idle :resample])
                            :offer (:plan response))]
          (assert (and (:continuation response) (:plan response)) (:error response))
          (spit output (str (json/write-str actual) "\n") :append true)
          (assert (= actual expect) (str "Offer mismatch at " (:turn board)))
          (println "matched" (:turn board) (get-in actual [:offer :credits]))
          (flush)
          (rt/next-author author sample response)))
      {} cases)
    (assert (pos? (count cases)))
    (println "PASS" (count cases) "unchanged decisions")
    (finally (iso/shutdown! pool) (shutdown-agents))))
