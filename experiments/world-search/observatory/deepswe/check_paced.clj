;; Replay one opening to the transport boundary and compare decisions on saved boards.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.allocation-pool :as pool] '[observatory.isolate :as iso]
         '[observatory.swe.bridge :as bridge] '[observatory.solve-port :as port]
         '[lain-harness.model-trace :as trace] '[search.adapter :as search]
         '[observatory.allocation-runtime :as runtime])

(let [[input output] *command-line-args*
      {:keys [library offer initial opening cases]} (json/read-str (slurp input) :key-fn keyword)
      compiler (search/prepare)
      prep (a/with-offer (a/prepare compiler) compiler offer)
      workers (iso/pool 1 8)
      provider (pool/open 4)
      bodies (atom {})
      transport (#'bridge/bounded-transport {:stream? true :temperature 1.0 :max-tokens 32768
                   :enable-thinking true :reasoning-effort "xhigh" :endpoint "http://127.0.0.1:1/v1"})
      stub (fn [id body _ _]
             (swap! bodies assoc id body)
             {:kind :reply :text "{}" :finish-reason "stop" :truncated? false})
      solver (port/open! {:prepared prep :roles ["architect" "left" "right" "tool" "late"]
                          :capacity 4 :remaining 512 :provider provider
                          :query! #(:answer (iso/pooled-query! workers %))
                          :invoke (fn [call uuid]
                                    (#'bridge/reply transport (assoc call :request-uuid uuid)))})
      rt (:rt solver)
      finish (fn [ticket]
               (let [thread (get @(:threads rt) ticket)]
                 (.join ^Thread thread 5000)
                 (assert (not (.isAlive ^Thread thread))))
               (assert (= [[ticket "accepted"]]
                          (mapv (juxt :lease :status) (:ready (port/poll! solver))))))]
  (try
    (with-redefs [trace/observe! stub]
      (let [args (select-keys opening [:ready :observations :protected :withdrawn])
            result (port/schedule! solver (assoc args :source [library initial]))
            ticket (get-in result [:issued 0 :request])]
        (println "Opening" (select-keys result [:status :issued :outputs :error :wake-ms]))
        (flush)
        (assert (= "scheduled" (:status result)))
        (assert (= (:issued result) (get-in opening [:decision :issued])))
        (assert (= (:outputs result) [{:role "architect" :tokens 24576 :thinking 20480}]))
        (port/start! solver ticket {:id (str (first ticket)) :messages [{:role "user" :content "Opening"}]})
        (finish ticket)
        (assert (= #{"2"} (set (keys @bodies))))
        (spit output (json/write-str @bodies))))
    (reduce
      (fn [[author clock] {:keys [source board carry]}]
        (let [observations (if carry (assoc-in board [:measurements :save-clock] clock) board)
              sample (assoc (if source {:source [library source] :prior (:retained author)}
                              (:callback author))
                            :observations observations :version (:turn board) :allow-restart true)
              response (a/propose! prep workers sample)
              entry (assoc (select-keys response [:brief :outputs :plan :error]) :turn (:turn board))
              saved (get-in response [:brief :save-clock])]
          (spit (str output ".jsonl") (str (json/write-str entry) "\n") :append true)
          (println (:turn board) (:plan response) saved)
          (flush)
          (assert (and (:continuation response) (:plan response)) (:error response))
          [(runtime/next-author author sample response) saved]))
      [{} nil] cases)
    (finally
      (port/close! solver)
      (iso/shutdown! workers)
      (shutdown-agents))))
