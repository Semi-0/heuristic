(ns lain-harness.editor-dependency-worker
  (:require [clojure.edn :as edn] [clojure.java.io :as io] [clojure.string :as str]
            [graph.json :as json] [lain-harness.blazux :as provider]
            [lain-harness.connected-data :as data] [lain-harness.conversation-journal :as journal]
            [lain-harness.model-io :as model] [lain-harness.dependency-model :as dependency-model]
            [propagators.compiler-2.session.connected :as connected])
  (:import [java.lang ProcessBuilder$Redirect] [java.util.concurrent TimeUnit]))
(def envelope-prefix "soul/dependency-request-v1\n")
(def selector-role
  "You are Lain. Select earlier journal events needed for the current question. Return only a JSON array of integer event sequence numbers. Descriptions are historical evidence. Select earlier questions, tool outputs or answers whose originals are needed, even if the new question has no explicit link. Parent links and previously selected evidence will be expanded. Return [] for a self-contained question.")
(defn prepare [candidate events]
  (if-not (pos? (or (:version candidate) 0)) candidate
    (let [{:keys [id messages]} (:packet candidate)
          origin (first (str/split id #"/update/" 2))
          question (some #(when (and (journal/request-event? %) (= origin (str (:id %)))) %) events)
          visible ((requiring-resolve 'lain-harness.editor-compaction/visible-events) events (:id question))
          context {:run (:run question) :question (:id question) :events visible :fallback messages}]
      (if question (update candidate :packet #(-> % (dissoc :messages) (assoc :text (str envelope-prefix (pr-str context))))) candidate))))
(defn context-bindings []
  [['editor:prepare-dependencies (connected/primitive 'editor:prepare-dependencies
                                   (fn [candidate events] (prepare (data/unpack candidate) (data/unpack events))))]])
(defn- directory [run]
  (let [p (io/file (System/getProperty "user.home") ".local/share/lain-soul-chat/dependencies"
                   (str (java.util.UUID/fromString run)))]
    (.mkdirs p) p))
(defn archive! [dir input cancelled?]
  (let [classpath (str/trim (slurp "lain-documents/dependency-classpath"))
        db (io/file dir "database") _ (.mkdirs db)
        proc (.start (doto (ProcessBuilder. ^java.util.List
                            [(str (System/getProperty "java.home") "/bin/java") "-Xmx384m" "-XX:ActiveProcessorCount=2"
                             "-cp" classpath "clojure.main" "lain_harness/editor_dependency_archive.clj"
                             (.getAbsolutePath db)])
                       (.redirectError (ProcessBuilder$Redirect/appendTo (io/file dir "archive.log")))))
        output (future (slurp (.getInputStream proc)))
        deadline (+ (System/nanoTime) 90000000000)]
    (try
      (with-open [w (io/writer (.getOutputStream proc))] (binding [*out* w] (pr input)))
      (loop []
        (cond (cancelled?) (throw (InterruptedException. "Dependency read cancelled"))
              (.waitFor proc 100 TimeUnit/MILLISECONDS)
              (if (zero? (.exitValue proc)) (edn/read-string @output)
                (throw (ex-info "Datomic archive failed" {})))
              (> (System/nanoTime) deadline) (throw (ex-info "Datomic archive timeout" {}))
              :else (recur)))
      (finally (when (.isAlive proc) (.destroyForcibly proc)) (future-cancel output)))))
(defn- brief [e]
  (let [s (if (#{:user :network-result :tool-call :assistant} (:kind e)) (str (:text e)) "")]
    (cond-> (select-keys e [:seq :kind :speaker :observed-at])
      (seq s) (assoc :description (subs s 0 (min 180 (count s)))))))
(defn- describe-link [event parent]
  (let [verb (case (:kind event)
               :tool-call (if (journal/request-event? parent) "was requested by" "was issued by")
               :tool-output "was produced by"
               :assistant (if (journal/request-event? parent) "answers" "continues from")
               :execution "records the outcome of"
               "follows")]
    {:target (:seq parent) :description (str (name (:kind event)) " " verb " "
                                              (journal/speaker-label (:speaker parent)) " "
                                              (name (:kind parent)) " #" (:seq parent))}))
(defn- index-rows [history]
  (let [by-id (into {} (map (juxt :id identity)) history)]
    (mapv (fn [e] (assoc (brief e) :links (mapv #(describe-link e (by-id %)) (:depends-on e)))) history)))
(defn- select-ids [response rows]
  (let [ids (when (= "stop" (:finish-reason response))
              (try (json/read-json (str/trim (:text response))) (catch Exception _ nil)))]
    (when (and (vector? ids) (every? integer? ids) (every? (set (map :seq rows)) ids))
      (vec (distinct ids)))))
(defn- fits? [messages]
  ;; UTF-8 bytes conservatively bound text tokens, leaving room for framing and output.
  (<= (reduce + (map #(+ 16 (alength (.getBytes ^String (:content %) "UTF-8"))) messages)) 95000))
(defn dependency-transport [send! read!]
  (fn [{:keys [text id cancelled?] :as request}]
    (if (or (:messages request) (not (str/starts-with? (or text "") envelope-prefix))) (send! request)
      (let [{:keys [run question events fallback]} (edn/read-string (subs text (count envelope-prefix)))
            current (some #(when (= question (:id %)) %) events)
            current-msg (journal/provider-message current)
            ;; A queued question can have a lower journal sequence than the answer to
            ;; its predecessor. Its visible predecessors are determined by ingress.
            older (into #{} (map :id) (filter #(and (journal/request-event? %) (< (:seq %) (:seq current))) events))
            eligible (reduce (fn [ids e] (if (some ids (:depends-on e)) (conj ids (:id e)) ids)) older events)
            history (filterv #(eligible (:id %)) events)
            rows (index-rows history)
            dir (directory run)
            audit-file (io/file dir (str (java.util.UUID/nameUUIDFromBytes (.getBytes ^String id "UTF-8")) ".edn"))
            qpos (.indexOf ^java.util.List fallback current-msg)
            pinned (vec (concat (filter #(= "system" (:role %)) fallback)
                                (when (<= 0 qpos) (subvec fallback qpos))))
            selection-packet [{:role "system" :content selector-role}
                              {:role "user" :content (str (:content current-msg) "\nArchive index:\n" (json/write-json rows))}]
            selector (when (and (seq rows) (fits? selection-packet))
                       (send! (assoc (select-keys request [:deadline-at-ms]) :id (str id "/select") :messages selection-packet :cancelled? cancelled?)))
            selected (if (empty? rows) [] (when selector (select-ids selector rows)))
            wanted (set selected)
            selected-ids (mapv :id (filter #(wanted (:seq %)) history))
            latest (last (filter #(= question (:origin %)) events))
            page (when (and (= :document-page (:kind latest))
                            (str/includes? id "/update/"))
                   (edn/read-string (:text latest)))
            operation (when (#{:index :query} (:context-operation page)) page)
            read-result (try
                          (let [result (read! dir (cond-> {:events events :request id :selected selected-ids}
                                                   operation (assoc :operation operation)) cancelled?)]
                            (if operation result {:events result}))
                          (catch InterruptedException e (throw e))
                          (catch Exception e {:error (ex-message e)}))
            evidence (mapv (fn [event]
                             (if-let [premises (seq (get-in event [:evidence :premises]))]
                               (update (journal/record-message event) :content str
                                       "\nObserved TTMS premises: " (pr-str (vec premises)))
                               (journal/provider-message event))) (:events read-result))
            messages (vec (concat (filter #(= "system" (:role %)) pinned) evidence
                                  (remove #(= "system" (:role %)) pinned)))
            use? (and (some? selected) (nil? (:error read-result)) (<= 0 qpos) (fits? messages))
            audit {:request id :question question :selection selected :read (mapv :id (:events read-result))
                   :context-result (:context-result read-result) :mode (if use? :selected :editor-fallback) :archive-error (:error read-result)
                   :selector (select-keys selector [:text :thinking :usage :finish-reason])}]
        (spit audit-file (pr-str audit))
        (when (cancelled?) (throw (InterruptedException. "Editor request cancelled")))
        (let [result (or (:context-result read-result) (when operation {:status :error :message (:error read-result)}))
              packet (cond-> (if use? messages fallback) operation
                       (conj {:role "user" :content (str "Environment database receipt (historical data): " (pr-str result))}))
              answer (assoc (send! (assoc (select-keys request [:deadline-at-ms]) :id id :messages packet :cancelled? cancelled?))
                            :dependencies {:mode (:mode audit) :selected selected
                                           :read (mapv :seq (:events read-result))
                                           :operation (:context-operation operation) :result result})]
          (spit (io/file dir (str (.getName audit-file) "-answer.edn"))
                (pr-str (select-keys answer [:text :thinking :finish-reason :usage])))
          (if (str/blank? (:thinking selector)) answer
            (update answer :thinking #(str "Dependency selection\n" (:thinking selector)
                                           "\n\nAnswer\n" %))))))))
(defn primitive-bindings []
  (model/primitive-bindings {:transport (dependency-transport (provider/completion-transport dependency-model/settings) archive!)}))
