(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.java.io :as io] '[lain-harness.blazux :as qwen]
         '[lain-harness.experiment-observation :as obs] '[lain-harness.soul-session :as soul]
         '[lain-harness.model-io-session :as model]
         '[propagators.compiler-2.session :as s] '[propagators.compiler-2.session.connected :as c]
         '[propagators.compiler-2.session.host :as host])
(let [out (first *command-line-args*) file #(io/file out %)
      ask (str "Prior report\n" (slurp (file "planner-report.md")) "\nObserved controls and original example\n"
               (slurp (file "verification.edn")))
      owner (host/open! (model/compiler))
      provider (qwen/completion-transport {:thinking-token-budget 1024 :enable-thinking true
                                           :reasoning-effort "medium"})]
  (try
    (host/extend! owner (soul/extension owner (atom [])))
    (host/extend! owner (obs/facilities))
    (host/extend! owner (model/declaration (System/getenv "LAIN_HARNESS_ROOT") "experiments/guide-audit/readback.lain"
                          {:transport (fn [r] (spit (file "readback-request.edn") (pr-str (:messages r))) (provider r))}))
    (host/publish-input! owner (fn [ss] [(s/publication-input (s/binding-cell ss 'evidence) ask)]))
    (host/step! owner)
    (let [deadline (+ (System/currentTimeMillis) 620000)]
      (loop []
        (let [v (c/payload (s/binding-value (host/current-session owner) 'reply))]
          (cond
            (:kind v) (do (spit (file "readback-metrics.edn") (pr-str (select-keys v [:kind :finish-reason :usage :http-status])))
                          (assert (= "stop" (:finish-reason v)))
                          (spit (file "corrected-note.md") (:text v)))
            (seq (host/failures owner)) (throw (first (host/failures owner)))
            (< (System/currentTimeMillis) deadline) (do (Thread/sleep 200) (recur))
            :else (throw (ex-info "Readback timed out" {}))))))
    (finally (host/close! owner) (shutdown-agents))))
