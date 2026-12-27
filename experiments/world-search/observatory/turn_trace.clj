(ns observatory.turn-trace
  "Optional single-owner observation of counted turns. Build every public
   event from a fixed set of fields. Never serialize a request or a reply."
  (:require [clojure.java.io :as io]
            [observatory.site :as site]
            [observatory.trace :as trace]))

(defn- aliases [prefix]
  (let [seen (atom {})]
    (fn [id]
      (or (get @seen id)
          (let [label (str prefix (inc (count @seen)))]
            (swap! seen assoc id label)
            label)))))

(defn- projection [label packet]
  (assoc (select-keys packet [:status :path :tokens :reserve :limit :available
                              :base-ns :select-ns :retrieve-and-count-ns :worker-ns :error])
         :ids (mapv label (:ids packet))))

(defn- guarded [write!]
  ;; A failed observer must not make an accepted reply, stored observation
  ;; or grant look retryable. Keep the written prefix and flag it incomplete.
  (let [enabled (atom true)]
    (fn [& args]
      (when @enabled
        (try (apply write! args)
             (catch Exception _
               (reset! enabled false)
               (binding [*out* *err*]
                 (println "Context replay incomplete. Observer disabled."))))))))

(defn observe
  "Decorate the bridge's serial port. A journal entry for a projection
   precedes handoff to inference, so it never claims provider acceptance."
  [port emit]
  (let [label (aliases "E")
        scope (aliases "R")
        verified (atom false)
        emit (guarded emit)
        record (fn [action data] (emit :context (assoc data :action action)))
        trial (fn [key {:keys [incumbent candidate targets] :as result}]
                (record :trial
                  (cond-> (assoc (select-keys result [:status :parent :version :cursor :error :worker-ns
                                                      :phase :elapsed-ns :ancestor])
                                 :scope (scope key))
                    candidate (assoc :incumbent (projection label incumbent)
                                     :candidate (projection label candidate)
                                     :targets (mapv (comp label keyword) targets)))))
        publish (fn [reader {:keys [subject view]} {:keys [context] :as result}]
                  (doseq [receipt (:trials context)] (trial [reader subject] receipt))
                  (record :compose (cond-> (assoc (select-keys context [:review :author-blocked :background :rescue])
                                     :scope (scope [reader subject]) :version (:version context)
                                     :author (or (true? view) (true? (:author context)))
                                     :packet (projection label context))
                                     (contains? context :observed)
                                     (assoc :observed (mapv label (:observed context)))))
                  result)]
    (record :open {:title "Evidence ranking" :mode "Redacted"})
    (assoc port
      :remember
      (fn [entry]
        (let [result ((:remember port) entry)]
          (record :remember {:id (label (:id result)) :tokens (:tokens result)
                             :needs (mapv (comp label keyword) (:needs entry))})
          result))
      :withdraw
      (fn [ids]
        (let [result ((:withdraw port) ids)]
          (record :withdraw {:ids (mapv label (:withdrawn result))})
          result))
      :compose
      (fn [reader input] (publish reader input ((:compose port) reader input)))
      :delegate
      (fn [{:keys [reader subject] :as invite} id]
        (publish reader {:subject subject} ((:delegate port) invite id)))
      :retire
      (fn [reader grant]
        ((:retire port) reader grant)
        (record :offer {:scope (scope [reader (:subject grant)])
                        :parent (:version grant) :status :retired}))
      :publish
      (fn [reader input commit] (publish reader input ((:publish port) reader input commit)))
      :offer
      (fn [reader grant reply]
        (let [status ((:offer port) reader grant reply)]
          (record :offer {:scope (scope [reader (:subject grant)])
                          :parent (:version grant) :status status})
          status))
      :trial
      (fn [{:keys [reader subject required] :as input}]
        (let [t (System/nanoTime)
              result ((:trial port) input)]
          (trial [reader subject] (assoc result :elapsed-ns (- (System/nanoTime) t)
                                                :targets required))
          result))
      :verified (fn [n] (when (compare-and-set! verified false true)
                          (record :verified {:premise-count n})))
      :closed (fn [] (when-not @verified (record :closed {}))))))

(defn attach! [port]
  (if-let [root (not-empty (System/getenv "OBS_VIEW_TRACE"))]
    (let [dir (io/file root (str (random-uuid)))
          file (io/file dir (str (System/currentTimeMillis) "-context.jsonl"))
          follow (delay (site/follow! dir (.getName file)))
          sink (fn [e]
                 (when (zero? (:seq e)) (io/make-parents file))
                 (spit file (str (trace/encode e) "\n") :append true)
                 (@follow e))
          {:keys [emit events]} (trace/journal sink nil)
          monitored (observe port emit)]
      (assoc monitored :closed
             (guarded
               (fn []
                 ((:closed monitored))
                 (when (some #(#{:verified :closed} (:action %)) @events)
                   (site/export! (io/file dir "replay.html") [{:name (.getName file) :events @events}]))))))
    port))
