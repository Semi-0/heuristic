;; Local test transport. Only the trusted fixture can mark a grant live.
;; The Lain plan decides who actually receives a grant and when.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge] '[lain-harness.completion :as completion]
         '[lain-harness.context-transport :as transport])

(let [dir (io/file (first *command-line-args*))
      scripts (json/read-str (slurp (io/file dir "replies.json")))
      port (Long/parseLong (System/getenv "OBS_INFERENCE_PORT"))
      live? (not= port 1)
      build completion/completion-transport
      counts (atom {})
      make (fn [settings]
             (assert (and (not= port 18320)
                          (= (:endpoint settings) (str "http://127.0.0.1:" port "/v1"))))
             (let [provider (when live? (build settings))]
               (fn [{:keys [id messages] :as request}]
                 (let [role (get (json/read-str (:content (nth messages 2))) "worker" "architect")
                       n (get (swap! counts update role (fnil inc 0)) role)
                       reply (get-in scripts [role (dec n)])]
                   (assert (re-matches #"[0-9a-f-]{36}" id))
                   (spit (io/file dir (str id ".json")) (json/write-str messages))
                   (if (= reply {"live" true})
                     (do (assert live?) (provider request))
                     (let [text (get reply "text")]
                       (assert (string? text) [role n])
                       {:kind :reply :text text :finish-reason "stop" :truncated? false
                        :usage {:prompt_tokens (count (json/write-str messages))
                                :completion_tokens 1}}))))))]
  (with-redefs [completion/completion-transport make]
    (if live?
      (bridge/-main)
      (with-redefs [transport/token-count (fn [body _] (count (json/write-str (:messages body))))]
        (bridge/-main)))))
