;; Invoked by probe.clj, which supplies the compiler fixture and original runtime scorers.
(require '[propagators.compiler-2.language.parser :as parser])
(def feedback-profile
  (assoc provider/sampling-defaults :model "qwen3.8-flash-next" :temperature 0.0
         :enable-thinking false :reasoning-effort nil :thinking-token-budget nil :max-tokens 4096))

(defn reflect-on-failures [send! dir contrast?]
  (let [request (str "Review these observations from your previous context and attention tasks. "
                     "Write yourself a short reusable working note for future sessions. "
                     "Consider what happened to the publication and the final reply. "
                     "Future inputs and runtime IDs may differ. Return one (reply \"your note\").\n"
                     (slurp (io/file experiment "fixtures/attention-failures.edn"))
                     (when contrast?
                       (str "\nOriginal stock request: " (tasks :attention)
                            "\nAt floor 10 the expected cumulative events were [], [3], [3], [3], [3 4]."
                            " Compare those to your actual publications. Trace one below-floor input"
                            " through your submitted program to its destination. Which connection was present or missing?"
                            "\nOriginal world request: " (tasks :world)
                            "\nEvery runtime check passed. The eighth turn returned an adoption receipt."
                            " No user-facing answer was delivered. Plan how to finish within the same budget."
                            " In your note, give concrete reusable actions for both tasks.")))
        initial [{:role "system" :content (prompt :revised)} {:role "user" :content request}]]
    (loop [messages initial turn 1]
      (let [answer (send! {:messages messages :cancelled? (constantly false)})
            source (:text answer)
            form (try (parser/read-form source) (catch Exception _ nil))]
        (spit (io/file dir (str "reflection-" turn ".edn")) (pr-str (select-keys answer [:text :finish-reason :usage])))
        (when-not (= "stop" (:finish-reason answer))
          (throw (ex-info "Feedback reflection did not finish" {})))
        (if (and (list? form) (= 2 (count form)) (= 'reply (first form))
                 (string? (second form)) (not (str/blank? (second form))))
          (let [owner (host/open! (session/create-session))]
            (try
              (install! owner [] (atom #{}))
              (let [note (execute! owner 0 source)]
                (when-not (= (second form) note) (throw (ex-info "Reflection reply did not evaluate" {})))
                (spit (io/file dir "note.txt") note)
                note)
              (finally (host/close! owner))))
          (if (= turn 1)
            (recur (conj messages {:role "assistant" :content source}
                         {:role "user" :content "Your note did not parse as one reply with one string argument. Resubmit your note as (reply STRING). Avoid double quotes inside the string."}) 2)
            (throw (ex-info "Feedback reflection requires one text reply" {}))))))))

(let [[_ output variant & extra] *command-line-args*
      _ (assert (and (empty? extra) (or (nil? variant) (= variant "contrast"))) "Optional feedback variant is contrast")
      contrast? (= variant "contrast")
      dir (io/file (or output (throw (ex-info "Supply a fresh evidence directory" {}))))
      _ (when-not (.mkdir dir) (throw (ex-info "Evidence directory already exists or could not be created" {})))
      send! (provider/completion-transport feedback-profile)
      cases (if contrast?
              [{:seed 428 :floor 19 :fresh-worlds 3} {:seed 531 :floor 23 :fresh-worlds 5}]
              [{:seed 214 :floor 13 :fresh-worlds 2} {:seed 317 :floor 17 :fresh-worlds 4}])]
  (try
    (spit (io/file dir "design.edn") (pr-str {:cases cases :profile feedback-profile :turn-limit 8 :contrast contrast?}))
    (let [note (reflect-on-failures send! dir contrast?)]
      (println "Reflection frozen. Starting paired runs.") (flush)
      (doseq [{:keys [seed] :as fixture} cases
              arm (if (even? seed) [:without-note :with-note] [:with-note :without-note])
              task [:history :attention :world]]
        (let [opts (cond-> (assoc fixture :require-reply? true) (= arm :with-note) (assoc :note note))
              row (assoc (attempt :live :revised task seed send! opts) :arm arm)
              file (str seed "-" (name arm) "-" (name task) ".edn")]
          (spit (io/file dir file) (pr-str row))
          (prn (select-keys row [:seed :arm :task :passed :explicit-reply :reply])) (flush))))
    (finally (shutdown-agents))))
