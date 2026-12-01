(ns lain-harness.editor-dependency-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [lain-harness.conversation-journal :as journal]))

(doseq [module ["editor_turns" "editor_compaction" "editor_dependency_worker" "editor_chronological_request"]]
  (load-file (str (io/file (System/getenv "LAIN_HARNESS_ROOT") "experiments/editor-chat" (str module ".clj")))))
(alias 'worker 'lain-harness.editor-dependency-worker)

(deftest queued-input-and-selection
  (let [run (str (random-uuid))
        event (fn [n kind text parents]
                {:id (keyword (str "e" n)) :run run :seq n :kind kind :speaker :semi :text text :depends-on parents})
        [role old current queued late] [(event 1 :environment "role" []) (event 2 :user "old" [])
                                        (event 3 :user "current" []) (event 4 :user "future" [])
                                        (event 5 :execution "old result" [:e2])]
        code (assoc (event 6 :assistant "(reply 42)" [:e2]) :speaker :lain
                    :evidence {:premises [{:source "reading" :revision 1}]})
        history [role old current queued late code]
        messages (mapv journal/provider-message [role old late current])
        prepared (worker/prepare {:version 2 :packet {:id ":e3" :messages messages}} history)
        dir (.toFile (java.nio.file.Files/createTempDirectory "soul-dependencies" (make-array java.nio.file.attribute.FileAttribute 0)))
        input (assoc (:packet prepared) :cancelled? (constantly false))]
    (try
      (with-redefs-fn {#'worker/directory (constantly dir)}
        (fn []
          (doseq [[selection expected] [["[5]" messages] ["[]" [(first messages) (last messages)]]
                                        ["[4]" messages]
                                        ["[6]" [(first messages)
                                                {:role "user"
                                                 :content (str "Lain assistant :e6 depends on [:e2]\n(reply 42)"
                                                               "\nObserved TTMS premises: [{:source \"reading\", :revision 1}]")}
                                                (last messages)]]]]
            (let [sent (atom [])
                  dispatch (fn [r] (swap! sent conj r) {:kind :reply :finish-reason "stop"
                                                       :text (if (= 1 (count @sent)) selection "(reply 1)")})
                  archive (fn [_ {:keys [events selected]} _]
                            (is (not-any? #(= :e4 (:id %)) events))
                            (cond (= [:e6] selected) [code] (seq selected) [old late] :else []))
                  invoke (worker/dependency-transport dispatch archive)]
              (invoke input)
              (is (= expected (:messages (last @sent))))
              (is (not (.contains (pr-str (:messages (first @sent))) "future")))))
          (is (= {:text "plain prompt"} ((worker/dependency-transport identity nil) {:text "plain prompt"})))))
      (finally (doseq [f (reverse (file-seq dir))] (.delete f))))))

(deftest database-page-resumes-with-receipt
  (let [dir (.toFile (java.nio.file.Files/createTempDirectory "soul-query" (make-array java.nio.file.attribute.FileAttribute 0)))
        question {:id :q :seq 1 :kind :user :speaker :semi :text "find it" :depends-on []}
        operation {:context-operation :query :args ["paper"]}
        page {:id :page :seq 2 :origin :q :kind :document-page :text (pr-str operation)}
        envelope {:run "test" :question :q :events [question page]
                  :fallback [(journal/provider-message question)]}
        receipt {:status :ok :claims [{:source 4 :target 2}]}
        call (worker/dependency-transport
              (fn [{:keys [messages]}]
                (is (.contains (:content (last messages)) (pr-str receipt)))
                {:text "(reply 4)"})
              (fn [_ request _]
                (is (= operation (:operation request)))
                {:events [] :context-result receipt}))]
    (try
      (with-redefs-fn {#'worker/directory (constantly dir)}
        #(let [result (call {:id ":q/update/1" :text (str worker/envelope-prefix (pr-str envelope))
                             :cancelled? (constantly false)})]
           (is (= receipt (get-in result [:dependencies :result])))))
      (finally (doseq [f (reverse (file-seq dir))] (.delete f))))))

(deftest transcript-identifies-evidence-with-and-without-a-cell-name
  (load-file (str (io/file (System/getenv "LAIN_HARNESS_ROOT") "experiments/editor-chat/editor_response_labels.clj")))
  (let [events [{:id :q :seq 2 :kind :user :speaker :semi :text "What time is it?"
                 :evidence {:cell-name "user-input"}}
                {:id :a :seq 3 :kind :assistant :speaker :lain :text "(reply (clock:now))"
                 :message-id ":q" :depends-on [:q]}
                {:id :r :seq 4 :kind :execution :speaker :lain :text "10:15 UTC"
                 :origin :q :message-id ":q" :depends-on [:a]}]
        turns {":q" {:text "10:15 UTC" :dependencies {:selected [2] :read [2 3]}}}
        result ((resolve 'lain-harness.editor-response-labels/transcript) nil events turns)
        text (:text (last (:entries result)))]
    (is (.contains text "Execution result “10:15 UTC” (#4)"))
    (is (.contains text "Lain’s code “(reply (clock:now))” (#3)"))
    (is (.contains text "Selected evidence: Semi’s message “What time is it?” (#2 · source cell user-input)"))))

(deftest ordinary-context-stays-chronological
  (let [prepare (resolve 'lain-harness.editor-chronological-request/prepare)
        candidate {:version 2 :packet {:id ":q/update/1" :messages [{:role "user" :content "history"}]}}
        query {:origin :q :kind :document-page :text "{:context-operation :query}"}]
    (with-redefs [worker/prepare (fn [_ _] :db)]
      (doseq [events [[] [(assoc query :origin :other)] [query {:origin :q :kind :cli-update}]
                      [(assoc query :text "#opaque/document []")]]]
        (is (= candidate (prepare candidate events))))
      (is (= :db (prepare candidate [query])))
      (is (= :db (prepare candidate [(assoc query :text "{:context-operation :index}")])))
      (is (= {:version 0} (prepare {:version 0} [query]))))))
