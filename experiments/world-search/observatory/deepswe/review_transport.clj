;; Diagnostic only. The optional second consultation must be enabled
;; by the trusted fixture before the session starts.
;; Decode the trusted envelope, never a worker's message or source.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge]
         '[lain-harness.completion :as completion] '[lain-harness.context-transport :as transport])
(let [dir (io/file (first *command-line-args*))
      scripts (json/read-str (slurp (io/file dir "replies.json")))
      opening? (.isFile (io/file dir "opening-only"))
      last-review (if (.isFile (io/file dir "second-consultation")) 3 2)
      port (Long/parseLong (System/getenv "OBS_INFERENCE_PORT"))
      live? (not= 1 port)
      build completion/completion-transport
      counts (atom {})
      requested (atom false)
      make (fn [settings]
             (assert (= (:endpoint settings) (str "http://127.0.0.1:" port "/v1")))
             (assert (not= 18320 port))
             (let [provider (when live? (build settings))]
               (fn [{:keys [id messages] :as request}]
                 (let [header (json/read-str (:content (nth messages 2)))
                       role (get header "worker" "architect")
                       n (get (swap! counts update role (fnil inc 0)) role)
                       review (= "consult" (get header "purpose"))]
                   (assert (re-matches #"[0-9a-f-]{36}" id))
                   (spit (io/file dir (str id ".json")) (json/write-str messages))
                   ;; A replacement plan may itself offer another review.
                   ;; Only the explicitly budgeted invitations reach the provider.
                   ;; Any further reply must be an explicit fixture.
                   (when (and review (<= n 2))
                     (assert (and (= role "architect") (= n 2)
                                  (compare-and-set! requested false true))))
                   (if (and live? (if opening?
                                    (and (= role "architect") (= n 1) (contains? header "active"))
                                    (and review (<= 2 n last-review))))
                     (provider request)
                     (let [{:strs [text delay_ms]} (get-in scripts [role (dec n)])]
                       (when delay_ms
                         (assert (and review (not live?) (<= 0 delay_ms 60000)))
                         (Thread/sleep delay_ms))
                       (assert (string? text) [role n])
                       {:kind :reply :text text :finish-reason "stop" :truncated? false
                        :usage {:prompt_tokens (count (json/write-str messages)) :completion_tokens 1}}))))))]
  (assert (not (and opening? (= last-review 3))))
  (with-redefs [completion/completion-transport make]
    (if live?
      (bridge/-main)
      (with-redefs [transport/token-count (fn [body _] (count (json/write-str (:messages body))))]
        (bridge/-main)))))
