(ns observatory.agents
  "Model workers receive immutable text requests. Only the scheduler resumes a ticket."
  (:require [clojure.string :as str]
            [lain-harness.completion :as completion]
            [observatory.tasks :as tasks]))

(defn live []
  (let [transport (completion/completion-transport
                   (cond-> {:timeout-ms 120000}
                     (System/getenv "GUIDE_ENDPOINT") (assoc :endpoint (System/getenv "GUIDE_ENDPOINT"))
                     (System/getenv "GUIDE_MODEL") (assoc :model (System/getenv "GUIDE_MODEL"))
                     (System/getenv "GUIDE_API_KEY") (assoc :api-key (System/getenv "GUIDE_API_KEY"))))]
    (fn [{:keys [prompt]}]
      (let [reply (transport {:id (str (random-uuid))
                              :messages [{:role "system" :content "Write Lain code. Return only source, without markdown."}
                                         {:role "user" :content prompt}]
                              :cancelled? #(.isInterrupted (Thread/currentThread))
                              :deadline-at-ms (+ 120000 (System/currentTimeMillis))})]
        (if (and (= :reply (:kind reply)) (= "stop" (:finish-reason reply))
                 (empty? (:tool-calls reply)) (not (:truncated? reply)))
          {:source (:text reply)
           :tokens (get-in reply [:usage :total_tokens])}
          {:error :incomplete-reply})))))

(defn scripted [task mode]
  (fn [{:keys [job revision]}]
    {:source (if job (tasks/scripted task job (or (= mode :direct) (> revision 1)))
                 (tasks/control-plan task mode))}))

(defn playback [events]
  (let [replies (filterv #(#{:reply :unavailable} (:type %)) events)
        key (juxt :id :revision)
        tape (into {} (map (juxt key #(if (= :unavailable (:type %))
                                        {:error (:reason %)}
                                        (select-keys % [:source :tokens]))) replies))]
    (when-not (= (count replies) (count tape))
      (throw (ex-info "Repeated reply in playback" {})))
    (with-meta
      (fn [request] (get tape (key request) {:error :missing-record}))
      {::playback {:schema (:schema (first events)) :capacity (:capacity (first events))
                   :notifications (mapv :queued (filter #(= :admit (:type %)) events))
                   :order (mapv key (remove #(= "architect" (:id %)) replies))}})))

(defn submit [invoke request & [notify]]
  (future
    (let [start (System/nanoTime)
          result
          (try
            (let [{:keys [source tokens error]} (invoke request)]
              (if (and (string? source) (<= 1 (count source) 32768) (not (str/blank? source))
                       (not (re-find #"[\x00-\x08\x0b\x0c\x0e-\x1f]" source)))
                {:source (str/trim source) :tokens (when (nat-int? tokens) tokens)
                 :latency (quot (- (System/nanoTime) start) 1000000)}
                {:error (or error :invalid-reply)}))
            (catch Exception _ {:error :transport-error}))]
      (when notify (notify [(:id request) (:revision request)] (System/nanoTime)))
      result)))
