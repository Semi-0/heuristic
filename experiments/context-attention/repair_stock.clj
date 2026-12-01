;; Replay the worker's own failed program and request a replacement using its observed events.
(def held-out-stock-inputs [[13 12 12 18 3] [24 6 5 5 13 0]])

(defn stock-replay [source inputs floor labeled?]
  (let [owner (host/open! (session/create-session))
        expected (vec (rest (reductions (fn [published [before after]]
                                          (cond-> published
                                            (and (< after floor) (not= before after))
                                            (conj (str (- floor after)))))
                                        [] (map vector (cons nil inputs) inputs))))]
    (try
      (install! owner [] (atom #{}))
      (let [result (execute! owner 0 source)
            form (last (reader/source-forms source))
            reply (when (and (seq? form) (= 'reply (first form)) (string? result) (not (str/blank? result))) result)
            events (stock-events! owner inputs)
            observed (published-values events)]
        (cond-> {:inputs inputs :expected expected :observed observed :reply reply
         :passed (boolean (and reply (= expected observed)))}
          labeled? (assoc :publishers events)))
      (catch Exception e {:inputs inputs :expected expected :error (ex-message e) :passed false})
      (finally (host/close! owner)))))

(if (= "deliver-stock" (first *command-line-args*))
  (let [[_ output checkpoint] *command-line-args*
        ;; Only training fields enter the model packet. The earlier held-out rows are excluded.
        {:keys [floor candidate training-after profile]} (edn/read-string (slurp checkpoint))
        {:keys [inputs error]} training-after
        _ (assert (and error (seq inputs)) "Expected an execution failure on the public training inputs")
        dir (io/file output)
        _ (when-not (.mkdir dir) (throw (ex-info "Supply a fresh evidence directory" {})))
        ask (provider/completion-transport profile)
        request [{:role "system" :content (prompt :revised)}
                 {:role "user" :content (str/replace (tasks :attention) "below 10" (str "below " floor))}
                 {:role "assistant" :content candidate}
                 {:role "user" :content (str "Compiler rejected your previous submission: " error
                                             ". Resubmit only executable top-level Lain forms and your reply.")}]]
    (try
      (let [answer (ask {:messages request :cancelled? (constantly false)})
            source (:text answer)
            _ (spit (io/file dir "response.edn") (pr-str (select-keys answer [:text :finish-reason :usage])))
            _ (when-not (= "stop" (:finish-reason answer)) (throw (ex-info "Incomplete delivery correction" {})))
            replay (fn [xs] (stock-replay source xs floor false))
            summary {:source source :diagnostic error :training (replay inputs)
                     :held-out (mapv replay held-out-stock-inputs)}]
        (spit (io/file dir "summary.edn") (pr-str summary))
        (prn {:training (get-in summary [:training :passed]) :held-out (mapv :passed (:held-out summary))}))
      (finally (shutdown-agents))))
  (let [[_ output prior-file variant & extra] *command-line-args*
        _ (assert (and (empty? extra) (or (nil? variant) (#{"labeled" "labeled-thinking"} variant))) "Stock variant must be labeled or labeled-thinking")
        labeled? (some? variant)
        prior (edn/read-string (slurp prior-file))
        _ (assert (and (= :attention (:task prior)) (= 214 (:seed prior)) (= :without-note (:arm prior))
                       (false? (:passed prior)) (= 1 (count (:trace prior)))) "Expected failed seed 214 stock control")
        dir (io/file output)
        _ (when-not (.mkdir dir) (throw (ex-info "Supply a fresh evidence directory" {})))
        floor 13 inputs (get-in prior [:score :inputs])
        original (get-in prior [:trace 0 :text])
        initial (stock-replay original inputs floor labeled?)
        _ (assert (and (not (:passed initial)) (= (:observed initial) (get-in prior [:score :observed]))) "Replay differs from original")
        profile (if (= variant "labeled-thinking")
                  (merge provider/sampling-defaults lain-harness.editor-model-io/sampling)
                  (assoc provider/sampling-defaults :temperature 0.0 :enable-thinking false :max-tokens 4096))
        send! (provider/completion-transport profile)
        task (str (str/replace (tasks :attention) "below 10" "below 13") " Finish with a brief sentence stating what you set up.")]
    (try
      (loop [messages [{:role "system" :content (prompt :revised)} {:role "user" :content task}
                       {:role "assistant" :content original}]
             audit initial attempt 1]
        (let [feedback (str "The runtime replay of your program disagreed with the requested publications. "
                            "Here are the cumulative events after each input: " (pr-str audit)
                            (when labeled?
                              "\nEach publisher label identifies the subscription that emitted that event. Find the first unexpected event, trace its label to your source, and keep only the publications the user requested.")
                            "\nInspect the extra or missing events. Submit your own complete replacement program "
                            "for a fresh child with the existing live stock cell. Include your reply.")
              messages (conj messages {:role "user" :content feedback})
              answer (send! {:messages messages :cancelled? (constantly false)})
              candidate (:text answer)
              repaired (if (= "stop" (:finish-reason answer)) (stock-replay candidate inputs floor labeled?)
                           {:passed false :error "Incomplete generation"})]
          (spit (io/file dir (str "edit-" attempt ".edn")) (pr-str {:source candidate :training repaired :usage (:usage answer)}))
          (if (and (not (:passed repaired)) (< attempt 2))
            (recur (conj messages {:role "assistant" :content candidate}) repaired (inc attempt))
            (let [replay (fn [source] (mapv #(stock-replay source % floor labeled?) held-out-stock-inputs))
                  summary {:profile profile :floor floor :attempts attempt :original original :candidate candidate
                           :training-before initial :training-after repaired
                           :before (replay original) :after (replay candidate)}]
              (spit (io/file dir "summary.edn") (pr-str summary))
              (prn {:attempts attempt :training (:passed repaired)
                    :before (mapv :passed (:before summary)) :after (mapv :passed (:after summary))})))))
      (finally (shutdown-agents)))))
