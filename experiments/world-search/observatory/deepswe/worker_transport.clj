;; Isolated arrival-order diagnostic. Only the worker named "tool" has a
;; provider. No completion content or model-selected path controls delivery.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge]
         '[lain-harness.completion :as completion] '[lain-harness.context-transport :as transport])

(let [dir (io/file (first *command-line-args*))
      scripts (json/read-str (slurp (io/file dir "replies.json")))
      port (Long/parseLong (System/getenv "OBS_INFERENCE_PORT"))
      live? (not= 1 port)
      build completion/completion-transport
      counts (atom {})
      gate (fn [id marker timeout deadline]
             (let [start (System/currentTimeMillis)
                   limit (min deadline (+ start timeout))
                   file (io/file dir marker)]
               (loop []
                 (when (and (not (.isFile file)) (< (System/currentTimeMillis) limit))
                   (Thread/sleep 10)
                   (recur)))
               (spit (io/file dir (str id ".gate.json"))
                 (json/write-str {:marker marker :observed (.isFile file)
                                  :start start :end (System/currentTimeMillis)}))))
      make (fn [settings]
             (assert (= (:endpoint settings) (str "http://127.0.0.1:" port "/v1")))
             (assert (not= 18320 port))
             (let [provider (when live? (build settings))]
               (fn [{:keys [id messages deadline-at-ms] :as request}]
                 (let [header (json/read-str (:content (nth messages 2)))
                       role (get header "worker" "architect")
                       n (get (swap! counts update role (fnil inc 0)) role)
                       measured (= role "tool")]
                   (assert (re-matches #"[0-9a-f-]{36}" id))
                   (spit (io/file dir (str id ".json")) (json/write-str messages))
                   (when (and (= role "right") (= n 2))
                     (gate id "decision-ready" 180000 deadline-at-ms))
                   (let [result (if (and measured live?)
                                  (provider request)
                                  (let [text (get-in scripts [role (dec n) "text"])]
                                    (assert (string? text) [role n])
                                    {:kind :reply :text text :finish-reason "stop" :truncated? false
                                     :usage {:prompt_tokens (count (json/write-str messages))
                                             :completion_tokens 1}}))]
                     ;; Hold only delivery. The model's entire response and
                     ;; usage have already been recorded at the proxy.
                     (when (and measured (= n 2) (contains? scripts "right"))
                       (spit (io/file dir "decision-ready") id)
                       (gate id "sibling-read" 10000 deadline-at-ms))
                     result)))))]
  (with-redefs [completion/completion-transport make]
    (if live?
      (bridge/-main)
      (with-redefs [transport/token-count (fn [body _] (count (json/write-str (:messages body))))]
        (bridge/-main)))))
