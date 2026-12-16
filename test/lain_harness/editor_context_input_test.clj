(ns lain-harness.editor-context-input-test
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is]]
            [lain-harness.binding-struct :as bindings]
            [lain-harness.model-io-session :as setup]
            [lain-harness.model-io-test :refer [await! observed]]
            [lain-harness.soul-session :as soul]
            [lain-harness.session-exports :as exports]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.network :as net]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]))

(def root (System/getenv "LAIN_HARNESS_ROOT"))

(doseq [module ["editor_conversation" "editor_workspace" "editor_turns" "editor_compaction" "editor_dependency_worker"
                "editor_chronological_request" "editor_response_labels" "editor_chat_history"]]
  (load-file (str (io/file root "experiments/editor-chat" (str module ".clj")))))

(defn- definitions [file names]
  (->> (read-string (str "[" (slurp (io/file root file)) "]"))
       (filter #(and (= 'define (first %)) (contains? names (second %))))
       (map pr-str) (str/join "\n")))

(deftest wired-results-drive-the-same-worker
  (let [owner (host/open! (setup/compiler))
        calls (atom [])
        transport (fn [request]
                    (let [n (count (swap! calls conj request))
                          task (-> request :messages last :content str/split-lines last)]
                      {:kind :reply :finish-reason "stop" :truncated? false
                       :text (cond
                               (= n 1)
                               "(define listening (let-cell [port] port))
                                (premise-input true :price-watch 1 listening)
                                (context:input :price (switch (* qty 2) listening))
                                (context:input :count qty) (context:input :file (file:read path))
                                (reply \"I will report changes.\") (context:input :late-file (file:read late-path))"
                               (= task "Pause price.")
                               "(premise-retract :price-watch 2 listening) (reply \"paused\")"
                               (= task "Resume price.")
                               "(premise-input true :price-watch 3 listening) (reply \"resumed\")"
                               (= task "Read the sample.") "(file:read \"sample.txt\")"
                               (= task "Quote the sample.") "(reply (file:read \"sample.txt\"))"
                               (= task "Group mistake.") "((define grouped-fixture 5) (reply \"inner\"))"
                               :else "(reply \"received\")")}))
        admit #(host/extend-source! owner %)
        publish (fn [sym value]
                  (host/publish-input! owner
                    (fn [s] [(session/publication-input (session/binding-cell s sym) value)])))
        journal #(observed owner 'chronology)
        completed #(count (filter (fn [e] (= :execution (:kind e))) (journal)))]
    (try
      (host/extend! owner (session/session-extension
                           {:id :soul :primitives (soul/facility-bindings
                                                    (session/environment (host/current-session owner))
                                                    (atom []) true)}))
      (host/extend! owner (setup/declaration root "conversation-session.lain" {:transport transport}))
      (host/extend! owner (session/session-extension
                           {:id :editor-context-test
                            :primitives (concat (bindings/primitive-bindings)
                                         (lain-harness.editor-workspace/primitive-bindings)
                                         (lain-harness.editor-conversation/primitive-bindings)
                                         (lain-harness.editor-compaction/history-bindings)
                                         (lain-harness.editor-chronological-request/primitive-bindings)
                                         (lain-harness.editor-chat-history/primitive-bindings)
                                         (lain-harness.editor-turns/tool-bindings))}))
      (admit (definitions "lib/session-effects.lain" '#{editor:context-events context:input}))
      (admit "(define qty (let-cell [port] port))
              (define path (let-cell [port] port))
              (define late-path (let-cell [port] port))
              (define seed (env:extend (empty-env)
                (env:struct :context:input context:input :premise-input premise-input :premise-retract premise-retract
                            :qty qty :reply reply :file:read file:read :path path :late-path late-path)))
              (define context \"Execute the request in Lain\")
              (define user-input (let-cell [port] port))
              (define codex-input :lain.data/empty)
              (define fixture-input :lain.data/empty)
              (define turns (let-cell [port] port))
              (chat:initialize turns (chat:empty))")
      (admit (definitions "experiments/editor-chat/soul-editor.lain"
                          '#{conversation-request chronology soul-model soul-run execution-receipt}))
      (admit "(editor:record-response (model:output soul-model) (editor:settled-receipt execution-receipt) turns)")
      (let [dir (java.nio.file.Files/createTempDirectory "context-input" (make-array java.nio.file.attribute.FileAttribute 0))
            file (.resolve dir "status.txt")
            other (.resolve dir "other.txt")
            release (promise)]
        (try
          (spit (.toFile file) "ready")
          (with-redefs-fn {#'lain-harness.editor-workspace/directory (fn [_] (deref release 30000 nil) dir)}
            (fn []
              (publish 'path "status.txt")
              (publish 'user-input {:car {:id "install" :payload "Connect price, count and file."} :cdr :lain.data/empty})
              (await! owner #(= :admitted (:status (observed owner 'execution-receipt))))
              (is (zero? (completed)))
              (deliver release true)
              (await! owner #(= 2 (completed)))
              (admit "(-> (premise-input \"status.txt\" :file-ready 1) late-path)")
              (await! owner #(= 3 (completed)))
              (spit (.toFile other) "new file")
              (publish 'path "other.txt")
              (await! owner #(= 4 (completed)))))
          (finally
            (deliver release true)
            (doseq [item [other file dir]] (java.nio.file.Files/deleteIfExists item)))))
      ;; Tool receipts trigger a continuation even when the source also contains reply.
      (is (str/includes? (-> @calls second :messages last :content) ":read"))
      (is (= "received" (:text (first (filter #(= :execution (:kind %)) (journal))))))
      (publish 'qty 7)
      (await! owner #(= 6 (completed)))
      (publish 'qty 7)
      (publish 'qty 8)
      (await! owner #(= 8 (completed)))
      (let [results (filter #(= :network-result (:kind %)) (journal))
            messages (map #(-> % :messages last :content) (drop 2 @calls))]
        (is (= #{":price = 14" ":count = 7" ":price = 16" ":count = 8"
                 ":file = ready" ":file = new file" ":late-file = ready"}
               (set (map :text results))))
        (is (= 7 (count results) (count messages)))
        (is (every? #(= :environment (:speaker %)) results))
        (is (= (map :text results) (map #(last (str/split-lines %)) messages)))
        (is (= 9 (count (distinct (map :id @calls))))))
      (let [ask (fn [id task]
                  (publish 'user-input {:car {:id id :payload task} :cdr :lain.data/empty}))
            events #(mapv :text (filter (fn [e] (= :network-result (:kind e))) (journal)))
            previous (count (events))]
        (ask "pause" "Pause price.")
        (await! owner #(= 9 (completed)))
        (doseq [qty [9 10]] (publish 'qty qty))
        (await! owner #(>= (completed) 11))
        (is (= [":count = 9" ":count = 10"] (subvec (events) previous)))
        (ask "resume" "Resume price.")
        (await! owner #(some #{":price = 20"} (events)))
        (publish 'qty 11)
        (await! owner #(>= (completed) 15))
        (is (= [":price = 20" ":price = 22"]
               (filterv #(str/starts-with? % ":price") (subvec (events) previous))))
        (is (= 16 (count @calls)))
        (let [dir (java.nio.file.Files/createTempDirectory "reply-step" (make-array java.nio.file.attribute.FileAttribute 0))
              sample (.resolve dir "sample.txt")]
          (try
            (spit (.toFile sample) "sample output")
            (with-redefs-fn {#'lain-harness.editor-workspace/directory (constantly dir)}
              (fn []
                (ask "raw-read" "Read the sample.")
                (await! owner #(= 16 (completed)))
                (is (= 18 (count @calls)))
                (is (str/includes? (-> @calls last :messages last :content) "sample output"))
                (is (= "received" (:text (last (journal)))))
                (ask "quoted-read" "Quote the sample.")
                (await! owner #(= 17 (completed)))
                (is (= 20 (count @calls)))
                (is (str/includes? (-> @calls last :messages last :content) "sample output"))
                (is (= "received" (:text (last (journal)))))
                (ask "grouped" "Group mistake.")
                (await! owner #(= 18 (completed)))
                (is (= 22 (count @calls)))
                (is (str/includes? (-> @calls last :messages last :content) "outer parentheses"))
                (is (= "received" (:text (last (journal)))))))
            (finally
              (doseq [item [sample dir]] (java.nio.file.Files/deleteIfExists item))))))
      (finally (host/close! owner)))))

(deftest extend-the-running-conversation
  (let [owner (host/open! (setup/compiler))
        before (session/session-identity (host/current-session owner))
        journal (atom [])
        transport (fn [request]
                    {:kind :reply :finish-reason "stop" :truncated? false
                     :text (if (= "first" (:id request)) "(reply 1)" "(reply (double-value 3))")})
        send! (fn [version id]
                (host/publish-input! owner
                  (fn [s] [(session/publication-input (session/binding-cell s 'candidate)
                            {:version version :packet {:id id :messages [{:role "user" :content id}]}})]))
                (await! owner #(= id (:response (observed owner 'receipt))))
                (let [entry (last @journal)]
                  (is (= id (:response entry)))
                  (connected/payload (net/network-cell-strongest (session/network (host/current-session owner))
                                                                 (:source-result-reference entry)))))]
    (try
      (host/extend! owner (soul/extension owner journal))
      (host/extend! owner (setup/declaration root "conversation-session.lain" {:transport transport}))
      (host/extend-source! owner "(define candidate (let-cell [port] port))
        (define process (session:open (empty-env) (session:packet candidate) (model)))
        (-> ((slot :environment) process) execution-environment)
        (define receipt ((slot :compilation) process))")
      (let [target (observed owner 'execution-environment)]
        (is (= :admitted (:status (exports/install! owner target '[reply]))))
        (is (= 1 (send! 1 "first")))
        (host/extend-source! owner "(define double-value (network [x] (+ x x)))")
        (is (= :admitted (:status (exports/install! owner target '[double-value]))))
        (is (= 6 (send! 2 "second")))
        (is (= ["first" "second"] (mapv :response @journal)))
        (is (= (select-keys before [:id :run-id])
               (select-keys (session/session-identity (host/current-session owner)) [:id :run-id]))))
      (finally (host/close! owner)))))
