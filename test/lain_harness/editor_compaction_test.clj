(ns lain-harness.editor-compaction-test
  (:require [clojure.string :as str]
            [clojure.test :refer [deftest is]]
            [lain-harness.conversation-journal :as journal]))

(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/experiments/editor-chat/editor_turns.clj"))
(load-file (str (System/getenv "LAIN_HARNESS_ROOT") "/experiments/editor-chat/editor_compaction.clj"))

(defn- packet [events]
  (get-in (#'lain-harness.editor-compaction/next-request events) [:packet :messages]))

(deftest queued-question-keeps-a-full-assignment-deadline
  (let [old {:id :first :kind :user :speaker :semi :text "first" :seq 1 :observed-at "2026-01-01T00:00:00Z"}
        new {:id :second :kind :user :speaker :semi :text "queued" :seq 2 :observed-at "2026-01-01T00:05:00Z"}
        done {:id :finished :kind :execution :message-id ":first" :speaker :lain :text "done" :seq 3
              :depends-on [:first] :observed-at "2026-01-01T02:00:00Z"}
        result {:id :cli :kind :cli-update :origin :second :speaker :cli :text "exit 1" :seq 4
                :depends-on [:second] :observed-at "2026-01-01T02:40:00Z"}
        deadline #(get-in (#'lain-harness.editor-compaction/next-request %) [:packet :deadline-at-ms])
        expected (.toEpochMilli (java.time.Instant/parse "2026-01-01T04:00:00Z"))]
    (is (= expected (deadline [old new done])))
    (is (= expected (deadline [old new done result])))))

(deftest threshold-and-event-recovery
  (let [role {:id :role :kind :environment :text "role" :seq 1}
        old {:id :old :kind :user :speaker :semi :text "" :seq 2}
        done {:id :done :kind :execution :message-id ":old" :speaker :lain :text "ok"
              :seq 3 :depends-on [:old]}
        current {:id :current :kind :user :seq 4 :speaker :codex :text "verify"}
        queued {:id :queued :kind :user :seq 5 :speaker :semi :text "future"}
        events [role old done current queued]
        cost lain-harness.session-context/estimated-tokens
        budget (- 98304 (reduce + (map cost (packet events))))
        at (assoc-in events [1 :text] (apply str (repeat (* 4 budget) "x")))
        above (update-in at [1 :text] str "xxxx")
        compact (packet above)
        read-page #'lain-harness.editor-compaction/journal-page
        receipt {:id :cli :kind :cli-update :speaker :cli :seq 6 :origin :current
                 :depends-on [:current] :text "CLI finished"}]
    (is (= 98304 (reduce + (map cost (packet at)))))
    (is (= 4 (count (packet at))))
    (is (str/starts-with? (:content (first compact)) "role\n\n"))
    (is (str/includes? (:content (first compact)) "Earlier context was compacted"))
    (is (= (journal/provider-message current) (last compact)))
    (is (<= (reduce + (map cost compact)) 20000))
    (is (= compact (packet above)))
    (is (= [:role :old :done :current] (mapv :id (:events (read-page above :current {:op :index :offset 0})))))
    (is (= (subs (get-in above [1 :text]) 0 2048)
           (:text (read-page above :current {:op :read :id :old :offset 0}))))
    (is (:error (read-page above :current {:op :read :id :queued :offset 0})))
    (is (str/includes? (:content (last (packet (conj above receipt)))) "CLI finished"))
    (let [long-cli (assoc receipt :text (str (get-in above [1 :text]) (apply str (repeat 100 "x"))))
          triggered (packet (conj events long-cli))]
      (is (str/includes? (:content (first triggered)) "Earlier context was compacted"))
      (is (str/includes? (:content (last triggered)) "(journal:read :cli 0)"))
      (is (= 2048 (:next (read-page (conj events long-cli) :current {:op :read :id :cli :offset 0})))))))

(deftest tool-records-are-evidence-and-assistant-messages-are-source
  (let [question {:id :first :kind :user :seq 1 :speaker :fixture :text "Look it up"}
        source {:id :code :kind :assistant :seq 2 :speaker :lain :depends-on [:first]
                :text "(journal:index 0)"}
        call {:id :call :kind :tool-call :seq 3 :speaker :lain :depends-on [:code]
              :text "[:journal:index [\"0\"]]"}
        done {:id :done :kind :execution :seq 4 :message-id ":first" :depends-on [:call] :text "done"}
        next-question (assoc question :id :next :seq 5 :text "Return the IDs")
        messages (packet [question source call done next-question])]
    (is (= [{:role "assistant" :content "(journal:index 0)"}]
           (filter #(= "assistant" (:role %)) messages)))
    (is (some #{{:role "user" :content "Journal record: Lain tool-call :call depends on [:code]\n[:journal:index [\"0\"]]"}}
              messages))
    (is (= (journal/provider-message next-question) (last messages)))))

(deftest script-write-feedback-in-next-request
  (let [write {:op :write :args ["/tmp/check.py" "print(42)"] :result "exit 0\n"}
        command (fn [output] {:op :cli :args ["python /tmp/check.py"] :result output})
        feedback (fn [records]
                   (let [tools (#'lain-harness.editor-compaction/feedback-tools records)]
                     (:content (last (packet [{:id :task :kind :user :seq 1 :speaker :semi :text "Check"}
                                              {:id :tools :kind :cli-update :seq 2 :speaker :cli
                                               :origin :task :text (pr-str tools)}])))))]
    (is (str/includes? (feedback [write]) "No execution recorded for this version"))
    (is (str/includes? (feedback [write (command "exit 0\n42")]) "42"))
    (is (not (str/includes? (feedback [write (command "exit 0\n42")]) "No execution recorded")))
    (is (str/includes? (feedback [write (command "exit 0\npython: can't open file '/tmp/check.py'")])
                       "That execution attempt failed"))
    (is (not (str/includes? (feedback [(assoc write :result "exit 1\npermission denied")])
                            "No execution recorded")))))
