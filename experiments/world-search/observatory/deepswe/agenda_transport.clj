;; Replace only completion delivery and counting for a local control.
;; No HTTP client. Save the actual messages for the independent reader.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.swe.bridge :as bridge]
         '[lain-harness.completion :as completion] '[lain-harness.context-transport :as transport])
(let [dir (io/file (first *command-line-args*))
      script (json/read-str (slurp (io/file dir "replies.json")))
      counts (atom {})
      send! (fn [{:keys [id messages deadline-at-ms]}]
              (let [role (or (get (json/read-str (:content (nth messages 2))) "worker") "architect")
                    n (get (swap! counts update role (fnil inc 0)) role)
                    scripted (get-in script [role (dec n)])
                    ;; Optional offline fixture. Select a reply using only
                    ;; the observations actually delivered after the header.
                    row (if-let [cases (get scripted "cases")]
                          (let [delivered (map #(json/read-str (:content %)) (drop 3 messages))
                                ;; A pre-journal script matches the complete original value.
                                ;; A script naming a ref must match the delivered ID as well.
                                seen (into (set delivered)
                                      (keep #(when (and (map? %) (string? (get % "ref"))
                                                        (re-matches #"turn-[1-9][0-9]*" (get % "ref")))
                                               (dissoc % "ref")))
                                      delivered)]
                            (some (fn [item]
                                    (when (or (not (contains? item "observed"))
                                              (contains? seen (get item "observed")))
                                      item)) cases))
                          scripted)
                    signal (get row "wait")]
                (assert (re-matches #"[0-9a-f-]{36}" id))
                (spit (io/file dir (str id ".json")) (json/write-str messages))
                (when (= role "late") (spit (io/file dir "late-started") "ready"))
                (assert row [role n])
                (when signal
                  (loop []
                    (when-not (.isFile (io/file dir signal))
                      (assert (< (System/currentTimeMillis) deadline-at-ms))
                      (Thread/sleep 15)
                      (recur))))
                (let [cut (boolean (get row "truncated"))
                      prompt (count (json/write-str messages))
                      amount (get row "completion" 1)
                      usage (cond-> {:prompt_tokens prompt :completion_tokens amount}
                              (contains? row "completion")
                              (assoc :total_tokens (+ prompt amount))
                              (contains? row "reasoning")
                              (assoc :completion_tokens_details {:reasoning_tokens (get row "reasoning")}))]
                  {:kind :reply :text (get row "text") :finish-reason (if cut "length" "stop") :truncated? cut
                   :usage usage})))]
  (with-redefs [completion/completion-transport (constantly send!)
                transport/token-count (fn [body _] (count (json/write-str (:messages body))))]
    (bridge/-main)))
