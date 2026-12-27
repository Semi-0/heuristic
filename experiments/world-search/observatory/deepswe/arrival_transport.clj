;; Record the actual messages on both branches. No synchronization between
;; workers. Only Tool and Late may use the metered loopback provider.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge]
         '[lain-harness.completion :as completion] '[lain-harness.context-transport :as transport])

(let [dir (io/file (first *command-line-args*))
      scripts (json/read-str (slurp (io/file dir "replies.json")))
      port (Long/parseLong (System/getenv "OBS_INFERENCE_PORT"))
      live? (not= 1 port)
      build completion/completion-transport
      counts (atom {})
      make (fn [settings]
             (assert (= (:endpoint settings) (str "http://127.0.0.1:" port "/v1")))
             (assert (not= 18320 port))
             (let [provider (when live? (build settings))]
               (fn [{:keys [id messages] :as request}]
                 (let [header (json/read-str (:content (nth messages 2)))
                       role (get header "worker" "architect")]
                   (assert (re-matches #"[0-9a-f-]{36}" id))
                   (spit (io/file dir (str id ".json")) (json/write-str messages))
                   (if (and live? (#{"tool" "late"} role))
                     (provider request)
                     (let [n (get (swap! counts update role (fnil inc 0)) role)
                           text (get-in scripts [role (dec n) "text"])]
                       (assert (string? text) [role n])
                       {:kind :reply :text text :finish-reason "stop" :truncated? false
                        :usage {:prompt_tokens (count (json/write-str messages))
                                :completion_tokens 1}}))))))]
  (assert (= (set (keys scripts))
             (if live? #{"architect" "right"} #{"architect" "right" "tool" "late"})))
  (with-redefs [completion/completion-transport make]
    (if live?
      (bridge/-main)
      (with-redefs [transport/token-count (fn [body _] (count (json/write-str (:messages body))))]
        (bridge/-main)))))
