;; Re-evaluate the exact author inputs in fresh isolated workers. A replay
;; checks policy offers only. It never grants a turn or invokes a provider.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso]
         '[observatory.allocation-runtime :as runtime]
         '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))

(defn replay [prepared events config pass]
  (let [{:keys [initial library]} (parsed (slurp config))
        pool (iso/pool 1 8)]
    (try
      (assert (= initial (:source (first events))))
      (assert (iso/reserve! pool :history))
      (reduce
        (fn [author [i {:keys [role source decision] :as event}]]
          (let [{:keys [observations status offer]} decision
                supplied (some? source)
                program (a/recorded-source library event)
                sample (assoc (if supplied {:source program :prior (:retained author)}
                                  (:callback author))
                              :version (:turn observations) :allow-restart true :observations observations)
                details (volatile! nil)
                query (fn [request]
                        (let [result (iso/pooled-query! pool request)]
                          (vreset! details (select-keys result [:use :startup-ns :prepared-ns]))
                          (:answer result)))
                start (System/nanoTime)
                reply (a/proposal! prepared query sample)
                duration (- (System/nanoTime) start)
                scheduled (= status "scheduled")
                fields [:agenda :brief :resample :reused :alarm :trials :retained :restart]]
            (assert (if scheduled
                      (and (= offer (:plan reply)) (:continuation reply)
                           (= (select-keys decision fields)
                              (parsed (json/write-str (select-keys reply fields))))
                           (not-any? reply [:learned :basis]))
                      (and (= "invalid" status) (= "" source) (nil? @details)
                           (= (:error decision) (:error reply))))
                    [pass i status offer reply])
            (println (json/write-str
                       (merge {:pass pass :config config :order i :role role
                               :elapsed-ns duration :phases (:phases-ns reply)
                               :reused (:reused reply) :issued (mapv :role (:issued decision))}
                              @details)))
            (flush)
            (if scheduled (runtime/next-author author sample reply) author)))
        {} (map-indexed vector events))
      (finally (iso/shutdown! pool)))))

(try
  (let [[journal & configs] *command-line-args*
        orders (filterv #(= "order" (:kind %)) (map parsed (str/split-lines (slurp journal))))
        prepared (a/prepare (search/prepare))]
    (assert (and (seq configs) (seq orders)))
    (doseq [[pass config] (map-indexed vector configs)]
      (replay prepared orders config pass)))
  (finally (shutdown-agents)))
