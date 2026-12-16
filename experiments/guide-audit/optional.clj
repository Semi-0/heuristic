(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.java.io :as io] '[clojure.data.json :as json] '[clojure.string :as str]
         '[lain-harness.blazux :as qwen] '[lain-harness.experiment-observation :as obs]
         '[lain-harness.model-io-session :as model] '[lain-harness.soul-session :as soul]
         '[propagators.compiler-2.session :as s] '[propagators.compiler-2.session.connected :as c]
         '[propagators.compiler-2.session.host :as host])
(let [[mode handoff destination temperature-arg effort endpoint] *command-line-args*
      _ (assert (#{"direct" "observe" "live"} mode))
      output #(io/file destination %)
      original #(slurp (io/file handoff %))
      task (if (= mode "live")
             (str "Write a short addition to How to Think in Lain for a new programmer. Choose one gap from the research handoff and illustrate it with a small example.\n\nWorker A\n"
                  (original "a-research.txt") "\n\nWorker B\n" (original "b-research.txt"))
             "Describe the result briefly.")
      settings (cond-> {:temperature (if temperature-arg (parse-double temperature-arg) 1.0)
                        :enable-thinking true :reasoning-effort (or effort "medium") :thinking-token-budget 2048}
                 endpoint (assoc :endpoint endpoint))
      engine (qwen/completion-transport settings)
      journal (atom []) calls (atom []) failures (atom [])
      transport (fn [request]
                  (let [id (:id request)]
                    (println "Request" id) (flush)
                    (swap! calls conj id)
                    (spit (output (str id "-request.json")) (json/write-str (:messages request)))
                    (try
                      (let [reply (if (= mode "live") (engine request)
                                    {:kind :reply :finish-reason "stop" :truncated? false :thinking ""
                                     :text (cond (= id "guide-note") "Observed these bindings."
                                                 (= mode "direct") "(-> (data:record :note \"Direct note.\") action)"
                                                 :else (str "(define empty-port (let-cell [port] port)) (define clash (let-cell [port] port)) (-> true clash) (-> false clash) "
                                                            "(define total (+ 3 4)) (-> (data:record :observe (data:record "
                                                            ":total (cell:reference total) :clash (cell:reference clash) "
                                                            ":empty (cell:reference empty-port))) action)"))})]
                        (spit (output (str id ".txt")) (:text reply))
                        (spit (output (str id "-metrics.edn")) (pr-str (dissoc reply :text :thinking)))
                        (when (not= "stop" (:finish-reason reply)) (swap! failures conj (:finish-reason reply)))
                        reply)
                      (catch Exception e (swap! failures conj (ex-message e)) (throw e)))))
      owner (host/open! (model/compiler))
      read-value #(c/payload (s/binding-value (host/current-session owner) %))]
  (try
    (host/extend! owner (soul/extension owner journal))
    (host/extend! owner (obs/facilities))
    (host/extend! owner (model/declaration (System/getenv "LAIN_HARNESS_ROOT") "experiments/guide-audit/optional.lain" {:transport transport}))
    (host/publish-input! owner (fn [ss] [(s/publication-input (s/binding-cell ss 'material) task)]))
    (host/step! owner)
    (let [deadline (+ (System/currentTimeMillis) (if (= mode "live") 620000 10000))]
      (loop []
        (when-let [e (first (host/failures owner))] (throw e))
        (when (seq @failures) (throw (ex-info "Transport failed" {:errors @failures})))
        (let [receipt (read-value 'admission) note (read-value 'note)]
          (cond
            (= :rejected (:status receipt)) (throw (ex-info "Source rejected" receipt))
            (string? note)
            (let [observed (read-value 'observation)]
              (spit (output "note.md") note)
              (when (= mode "observe")
                (assert (= {:total 7 :clash :contradictory :empty :unknown} observed))
                (assert (= ["guide" "guide-note"] @calls))
                (assert (str/includes? (slurp (output "guide-note-request.json")) ":contradictory")))
              (when (= mode "direct") (assert (= ["guide"] @calls)) (assert (= "Direct note." note))))
            (> (System/currentTimeMillis) deadline) (throw (ex-info "No published note before deadline" {}))
            :else (do (Thread/sleep 150) (recur))))))
    (finally
      (when (seq @journal)
        (let [nw (s/network (host/current-session owner))]
          (spit (output "locals.edn") (pr-str (mapv #(select-keys % [:frame :name :value])
              (obs/binding-views nw '#{action records references snapshot workspace plan receipt ready choice direct note selected view observations last-reply}))))
          (spit (output "workspace.edn") (pr-str (soul/overview nw [(read-value 'workspace) ["action" "clash" "total" "empty-port"]])))))
      (spit (output "run.edn") (pr-str {:calls @calls :transport-errors @failures
                 :bindings (into {} (for [n '[choice observation admission]] [n (try (read-value n) (catch Exception _ :unavailable))]))}))
      (spit (output "admissions.edn") (pr-str @journal))
      (host/close! owner) (shutdown-agents))))
