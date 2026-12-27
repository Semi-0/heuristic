(ns observatory.allocation-remote
  "A non-streaming completion owns a remote slot until a terminal reply or
   an independent release receipt. Disconnects are ambiguous."
  (:require [lain-harness.completion :as completion]))

(defrecord Remote [invoke interruptible?])

(defn remote? [transport] (instance? Remote transport))

(defn completions
  "messages maps an issue to a chat history. Only use disconnect-on-cancel?
   when a trusted channel can report provider release by X-Request-Id."
  [{:keys [endpoint disconnect-on-cancel? pool] :as options} messages]
  (when-not (and (string? endpoint) (seq endpoint) (not (:stream? options)))
    (throw (ex-info "Expected an explicit, non-streaming endpoint" {})))
  (let [send! (completion/completion-transport (dissoc options :disconnect-on-cancel? :pool))]
    (assoc (->Remote
      (fn [issue id]
        (let [reply (send! {:id (str id) :request-uuid id :messages (messages issue)
                            :cancelled? #(.isInterrupted (Thread/currentThread))})]
          (when-not (and (= :reply (:kind reply))
                         (#{"stop" "length" "tool_calls" "content_filter"} (:finish-reason reply)))
            (throw (ex-info "Missing terminal completion" {})))
          reply))
      (true? disconnect-on-cancel?)) :pool pool)))
