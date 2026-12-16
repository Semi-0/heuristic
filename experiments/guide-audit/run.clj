(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/tools/offline_uuid.clj"))
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[lain-harness.blazux :as qwen] '[lain-harness.experiment-observation :as obs]
         '[lain-harness.model-io-session :as model] '[lain-harness.soul-session :as soul]
         '[propagators.compiler-2.session :as s] '[propagators.compiler-2.session.connected :as c]
         '[propagators.compiler-2.session.host :as host])
(def root (System/getenv "LAIN_HARNESS_ROOT"))
(def out (first *command-line-args*))
(def corpus (json/read-str (slurp (io/file out "corpus.json"))))
(defn numbered [lines start] (str/join "\n" (map-indexed #(str (+ start %1) " " %2) lines)))
(def lines (str/split-lines (corpus "guide")))
(def inventory
  (str (str/join "\n" (filter #(str/starts-with? % "## ") lines))
       "\nPaths (length in lines):\n"
       (str/join "\n" (for [[path body] (sort-by key (dissoc corpus "guide"))]
                         (str path " " (count (str/split-lines body)))))))
(def task "Read How to Think in Lain alongside the kernel and real programs in Heuristic and the geometry constraint workbench. Find one omission worth teaching a new Lain programmer. What does a real program need, what does the guide already teach under the same or different terms, and what small example demonstrates the difference? Use your research workers and look for evidence against your conclusion.")
(defn passages [selection]
  (str/join "\n\n"
    (for [line (take 8 (remove str/blank? (str/split-lines selection)))
          :let [[_ path raw] (re-matches #"\s*(\S+)\s+([0-9]{1,7})\s*" line)
                body (corpus path) start (when raw (parse-long raw))]]
      (if (and body start (pos? start))
        (str path "\n" (numbered (take 110 (drop (dec start) (str/split-lines body))) start))
        (str "Unavailable selection: " line)))))
(defn write-file [path content] (spit (io/file out path) content))
(def engine (qwen/completion-transport {:enable-thinking true
                                        :thinking-token-budget 2048 :reasoning-effort "medium"}))
(def owner (host/open! (model/compiler)))
(def journal (atom []))
(defn transport [request]
  (let [id (:id request)]
    (println "Calling" id) (flush)
    (write-file (str id "-request.json") (json/write-str (select-keys request [:messages :id])))
    (try
      (let [reply (engine request)]
        (write-file (str id ".txt") (:text reply))
        (write-file (str id "-metrics.edn") (pr-str (dissoc reply :text :thinking)))
        (when (or (:truncated? reply) (not= "stop" (:finish-reason reply)))
          (write-file "failure.txt" (str id " " (:finish-reason reply))))
        reply)
      (catch Exception e (write-file "failure.txt" (str id " " (ex-message e) " " (ex-data e))) (throw e)))))
(defn read-port [port] (c/payload (s/binding-value (host/current-session owner) port)))
(try
  (host/extend! owner (soul/extension owner journal))
  (host/extend! owner (obs/facilities))
  (host/extend! owner (s/session-extension {:id ::corpus :primitives
                                            {'research:read (c/primitive 'research:read passages)}}))
  (host/extend! owner (model/declaration root "experiments/guide-audit/audit.lain" {:transport transport}))
  (host/publish-input! owner
    (fn [session] (mapv (fn [[port value]] (s/publication-input (s/binding-cell session port) value))
                        [['inventory inventory] ['guide (numbered lines 1)] ['task task]])))
  (host/step! owner)
  (let [deadline (+ (System/currentTimeMillis) 900000)]
    (loop []
      (when-let [error (first (host/failures owner))] (throw error))
      (when (.exists (io/file out "failure.txt")) (throw (ex-info "Provider stage failed" {})))
      (doseq [port '[admission editor-admission]]
        (when (= :rejected (:status (read-port port)))
          (throw (ex-info "Planner source rejected" {:port port}))))
      (if (string? (read-port 'synthesis))
        (write-file "planner-report.md" (read-port 'synthesis))
        (if (< (System/currentTimeMillis) deadline)
          (do (Thread/sleep 300) (recur)) (throw (ex-info "Audit deadline reached" {}))))))
  (finally (write-file "admissions.edn" (pr-str @journal)) (host/close! owner) (shutdown-agents)))
