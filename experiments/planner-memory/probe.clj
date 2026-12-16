(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.edn :as edn]
         '[clojure.java.io :as io]
         '[lain-harness.blazux :as provider]
         '[lain-harness.catalog :as catalog]
         '[lain-harness.context-store :as memory]
         '[lain-harness.experiment-observation :as observation]
         '[lain-harness.model-io-session :as model]
         '[lain-harness.soul-session :as soul]
         '[propagators.compiler-2.session :as session]
         '[propagators.compiler-2.session.connected :as connected]
         '[propagators.compiler-2.session.host :as host])

(let [[mode db-path evidence-dir] *command-line-args*
      writer? (= mode "write")
      missing? (= mode "missing")
      _ (assert (#{"write" "read" "missing"} mode))
      store (memory/install! (catalog/open! db-path))
      owner (host/open! (model/compiler))
      journal (atom [])
      calls (atom 0)
      record! (fn [name x] (spit (io/file evidence-dir name) (pr-str x)))
      read-cell #(connected/payload (session/binding-value (host/current-session owner) %))
      transport (provider/completion-transport {:enable-thinking true :reasoning-effort "medium"
                                               :thinking-token-budget 1024})
      task (if writer?
             (str "For the next equipment handoff send crate " (subs (str (random-uuid)) 0 8)
                  " to locker " (+ 10 (rand-int 90)) " after calibration.")
             "Which crate goes to which locker, and when?")
      result (atom nil)]
  (try
    (record! "identity.edn" (session/session-identity (host/current-session owner)))
    (host/extend! owner (soul/extension owner journal))
    (host/extend! owner (observation/facilities))
    (host/extend! owner (memory/facilities store))
    (host/extend! owner
      (model/declaration (System/getenv "LAIN_HARNESS_ROOT")
        (str "experiments/planner-memory/" (if writer? "write" "read") ".lain")
        {:transport (fn [request]
                      (swap! calls inc)
                      (record! "request.edn" (:messages request))
                      (let [reply (transport request)]
                        (record! "reply.edn" (dissoc reply :thinking))
                        reply))}))
    (host/publish-input! owner
      (fn [s] (mapv (fn [[port value]]
                      (session/publication-input (session/binding-cell s port) value))
                    [['task task] ['note-key (if missing? :handoff/absent :handoff/v1)]])))
    (host/step! owner)
    (let [deadline (+ (System/currentTimeMillis) 620000)]
      (loop []
        (when-let [e (first (host/failures owner))] (throw e))
        (let [out (read-cell 'outcome)
              page (when-not writer? (read-cell 'page))
              admission (read-cell 'admission)]
          (cond
            (= :rejected (:status admission)) (throw (ex-info "Planner source rejected" admission))
            (and missing? (= :error (:status page)) (zero? @calls)) (reset! result page)
            (and writer? (= :archived (:status out))) (reset! result out)
            (and (not writer?) (not missing?) (string? out)) (reset! result out)
            (> (System/currentTimeMillis) deadline) (throw (ex-info "No terminal result" {:out out :page page}))
            :else (do (Thread/sleep 100) (recur))))))
    (record! "result.edn" {:task task :outcome @result :calls @calls})
    (finally
      (record! "journal.edn" @journal)
      (record! "memory.edn" @(:journal store))
      (record! "closed.edn" (host/close! owner))
      (shutdown-agents))))
