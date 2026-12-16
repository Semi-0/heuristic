(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.java.io :as io] '[clojure.string :as str]
         '[clojure.data.json :as json] '[lain-harness.blazux :as provider]
         '[lain-harness.experiment-observation :as observation]
         '[lain-harness.model-io-session :as model] '[lain-harness.soul-session :as soul]
         '[propagators.compiler-2.session :as session]
         '[propagators.compiler-2.session.connected :as connected]
         '[propagators.compiler-2.session.host :as host])

(let [[destination] *command-line-args*
      out #(io/file destination %)
      root (System/getenv "LAIN_HARNESS_ROOT")
      task "Subscribe to the gauge. Report its first observed value and its current value after revision 2."
      token #(subs (str (random-uuid)) 0 8)
      initial (token) revised (token)
      _ (assert (not= initial revised))
      settings provider/sampling-defaults
      send! (provider/completion-transport settings)
      calls (atom []) receipts (atom [])
      transport (fn [{:keys [id messages] :as request}]
                  (swap! calls conj id)
                  (spit (out (str id "-messages.json")) (json/write-str messages))
                  (let [r (send! request)]
                    (spit (out (str id "-response.edn")) (pr-str (dissoc r :thinking)))
                    r))
      owner (host/open! (model/compiler))
      value #(connected/payload (session/binding-value (host/current-session owner) %))
      publish! (fn [name x]
                 (host/publish-input! owner (fn [s] [(session/publication-input (session/binding-cell s name) x)]))
                 (host/step! owner))
      wait! (fn [ready?]
              (let [deadline (+ (System/currentTimeMillis) (:timeout-ms settings) 10000)]
                (loop []
                  (when-let [error (first (host/failures owner))] (throw error))
                  (when (= :rejected (:status (value 'receipt))) (throw (ex-info "Source rejected" (value 'receipt))))
                  (when-not (ready?)
                    (when (> (System/currentTimeMillis) deadline)
                      (throw (ex-info "Deadline" {:calls @calls :receipt (value 'receipt) :transcript (value 'transcript)})))
                    (Thread/sleep 60) (recur)))))]
  (try
    (spit (out "inputs.edn") (pr-str {:task task :initial initial :revised revised :settings settings}))
    (host/extend! owner (soul/extension owner receipts))
    (host/extend! owner (observation/facilities))
    (host/extend! owner (model/declaration root "experiments/context-history/probe.lain" {:transport transport}))
    (publish! 'task task)
    (wait! #(and (= "gauge" (value 'subscribe)) (= :admitted (:status (value 'receipt)))))
    (publish! 'gauge {:revision 1 :value initial})
    (publish! 'gauge {:revision 2 :value revised})
    (when-not (= 4 (count (value 'transcript)))
      (throw (ex-info "Observation transcript incomplete after both publications" {:calls @calls})))
    (wait! #(map? (value 'snapshot-answer)))
    (let [messages #(json/read-str (slurp (out (str % "-messages.json"))) :key-fn keyword)
          bootstrap (messages "subscribe") history (messages "history") snapshot (messages "snapshot")
          original (:text (value 'subscription-source))
          answer #(str/trim (or (:text (value %)) ""))
          full (answer 'history-answer) latest (answer 'snapshot-answer)
          checks {:calls (= ["subscribe" "history" "snapshot"] @calls)
                  :complete (every? #(let [r (value %)] (and (= :reply (:kind r)) (= "stop" (:finish-reason r)) (false? (:truncated? r))))
                                    '[subscription-source history-answer snapshot-answer])
                  :current-binding (= {:revision 2 :value revised} (value 'gauge))
                  :bootstrap-blind (every? #(not (str/includes? (pr-str bootstrap) %)) [initial revised])
                  :observed-order (= [task original
                                      (str "Observation for subscription subscribe, binding gauge, revision 1: " initial)
                                      (str "Observation for subscription subscribe, binding gauge, revision 2: " revised)]
                                     (mapv :content (rest history)))
                  :roles (= ["system" "user" "assistant" "user" "user"] (mapv :role history))
                  :only-difference (= snapshot (into (subvec history 0 3) (subvec history 4)))
                  :withheld (not (str/includes? (pr-str snapshot) initial))
                  :history-answer (= full (str "FIRST=" initial " CURRENT=" revised))
                  :snapshot-answer (= latest (str "FIRST=UNKNOWN CURRENT=" revised))}]
      (spit (out "result.edn") (pr-str {:checks checks :history full :snapshot latest}))
      (prn checks)
      (assert (every? true? (vals checks))))
    (finally
      (spit (out "admissions.edn") (pr-str @receipts))
      (spit (out "bindings.edn") (pr-str (into {} (for [n '[subscribe active gauge first-reading revised-reading earlier current transcript full receipt]]
                                                    [n (try (value n) (catch Exception _ :unavailable))]))))
      (host/close! owner)
      (shutdown-agents))))
