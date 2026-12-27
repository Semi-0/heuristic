;; Compare whole offers on frozen observations. No model or action execution.
(require '[clojure.data.json :as json]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[search.adapter :as search])

(let [[input output] *command-line-args*
      {:keys [library offer cases]} (json/read-str (slurp input) :key-fn keyword)
      compiler (search/prepare)
      start (System/nanoTime)
      prepared (a/with-offer (a/prepare compiler) compiler offer)
      prepare (- (System/nanoTime) start)
      pool (iso/pool 1 8)]
  (try
    (reduce
      (fn [author {:keys [source board expect]}]
        (let [sample (assoc (if source {:source [library source] :prior (:retained author)}
                              (:callback author))
                            :observations board :version (:turn board) :allow-restart true)
              before (System/nanoTime)
              response (a/propose! prepared pool sample)
              elapsed (- (System/nanoTime) before)
              actual (assoc (select-keys response [:brief :alarm :from-sample :await-idle :resample
                                                   :agenda :outputs :restart :rescue])
                            :offer (:plan response))
              entry {:turn (:turn board) :actual actual :elapsed elapsed
                     :phase (:phases-ns response) :prepare prepare :error (:error response)}]
          (spit output (str (json/write-str entry) "\n") :append true)
          (assert (and (:continuation response) (:plan response)) (:error response))
          (assert (= actual expect) (str "Offer mismatch at " (:turn board)))
          (println "matched" (:turn board) (get-in actual [:offer :credits]) (quot elapsed 1000000) "ms")
          (flush)
          (rt/next-author author sample response)))
      {} cases)
    (assert (pos? (count cases)))
    (println "PASS" (count cases) "unchanged decisions")
    (finally (iso/shutdown! pool) (shutdown-agents))))
