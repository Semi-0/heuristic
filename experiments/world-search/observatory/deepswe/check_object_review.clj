;; Reproduce the dispatch, idle watch, timed consultation and worker
;; grant. Capture the normal traced requests just before network IO.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.allocation-pool :as pool] '[observatory.isolate :as iso]
         '[observatory.swe.bridge :as bridge] '[observatory.solve-port :as port]
         '[lain-harness.model-trace :as trace] '[search.adapter :as search])

(let [[input output] *command-line-args*
      {:keys [library offer initial orders]} (json/read-str (slurp input) :key-fn keyword)
      compiler (search/prepare)
      prep (a/with-offer (a/prepare compiler) compiler offer)
      workers (iso/pool 1 8)
      provider (pool/open 4)
      bodies (atom {})
      release (promise)
      transport (#'bridge/bounded-transport {:stream? true :temperature 1.0 :max-tokens 12288
                   :enable-thinking true :reasoning-effort "xhigh" :endpoint "http://127.0.0.1:1/v1"})
      stub (fn [id body _ _]
             (swap! bodies assoc id body)
             (when (= "7" id) @release)
             {:kind :reply :text "{}" :finish-reason "stop" :truncated? false})
      solver (port/open! {:prepared prep :roles ["architect" "left" "right" "tool" "late"]
                          :capacity 4 :remaining 9 :provider provider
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
      (doseq [[i row] (map-indexed vector orders)]
        (when (= i 2)
          (reset! (:wake-at rt) (dec (System/nanoTime)))
          (assert (:alarm (port/poll! solver))))
        (let [args (select-keys row [:ready :observations :protected :withdrawn])
              result (port/schedule! solver (assoc args :source (when (zero? i) [library initial])))
              issued (:issued result)]
          (println i (select-keys result [:status :issued :outputs :error]))
          (flush)
          (assert (= "scheduled" (:status result)))
          (assert (= issued (get-in row [:decision :issued])))
          (assert (= (:outputs result) (when (= 2 i) [{:role "architect" :tokens 1536
                                                        :thinking 1024 :json-object true}])))
          (doseq [{ticket :request} issued]
            (let [call {:id (str (first ticket)) :messages [{:role "user" :content "One JSON object."}]}]
              (assert (try (port/start! solver ticket (assoc call :json-object true)) false
                           (catch clojure.lang.ExceptionInfo _ true)))
              (port/start! solver ticket call))
            (when-not (= 2 i) (finish ticket)))))
      (deliver release true)
      (finish [7 "architect"])
      (assert (and (= #{"2" "7" "9"} (set (keys @bodies))) (empty? @(:requests provider))))
      (spit output (json/write-str @bodies))
      (println "PASS scheduled and settled three synthetic turns"))
    (finally
      (deliver release true)
      (port/close! solver)
      (iso/shutdown! workers)
      (shutdown-agents))))
