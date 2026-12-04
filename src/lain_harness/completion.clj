(ns lain-harness.completion
  "Bounded HTTP transport for the model IO experiment. No compiler state."
  (:require [clojure.string :as str]
            [graph.json :as json]
            [clojure.java.io :as io])
  (:import [java.net URI]
           [java.net.http HttpClient HttpClient$Version HttpRequest HttpRequest$BodyPublishers HttpResponse$BodyHandlers]
           [java.time Duration]
           [java.util.concurrent TimeUnit TimeoutException]))

(defn- await-response! [pending cancelled?]
  (try
    (loop []
      (when (cancelled?) (throw (InterruptedException. "Request cancelled")))
      (let [response (try (.get pending 50 TimeUnit/MILLISECONDS)
                          (catch TimeoutException _ ::waiting))]
        (if (= ::waiting response) (recur) response)))
    (finally (.cancel pending true))))

(def sampling-defaults {:temperature 1.0 :enable-thinking true :max-tokens 12288 :timeout-ms 600000})

(defn- streamed-reply [body cancelled? deadline on-text on-thinking]
  (with-open [stream body]
    (let [watch (future
                  (loop []
                    (if (or (cancelled?) (>= (System/nanoTime) deadline))
                      (.close stream)
                      (do (Thread/sleep 50) (recur)))))
          answer (StringBuilder.)
          thinking (StringBuilder.)]
      (try
        (with-open [reader (io/reader stream :encoding "UTF-8")]
          (loop [usage nil finish nil]
            (when (cancelled?) (throw (InterruptedException. "Request cancelled")))
            (when (>= (System/nanoTime) deadline) (throw (ex-info "Model stream timed out" {:model-diagnostic "Model stream timed out"})))
            (let [line (.readLine reader)]
              (when (nil? line) (throw (ex-info "Incomplete model stream" {:model-diagnostic "Incomplete model stream"})))
              (if-not (str/starts-with? line "data:")
                (recur usage finish)
                (let [payload (str/trim (subs line 5))]
                  (if (= "[DONE]" payload)
                    (if finish
                      {:kind :reply :text (str answer) :thinking (str thinking) :http-status 200
                       :usage usage :finish-reason finish :truncated? (= finish "length")}
                      (throw (ex-info "Missing stream finish reason" {:model-diagnostic "Missing stream finish reason"})))
                    (let [event (json/read-json payload)
                          choice (first (:choices event))
                          delta (:delta choice)
                          content (:content delta)
                          reasoning (or (:reasoning_content delta) (:reasoning delta))]
                      (when (or (:error event) (not (sequential? (:choices event)))
                                (and content (not (string? content)))
                                (and reasoning (not (string? reasoning))))
                        (throw (ex-info "Malformed model stream" {:model-diagnostic "Malformed model stream"})))
                      (when (seq reasoning)
                        (.append thinking ^String reasoning)
                        (when on-thinking (on-thinking reasoning)))
                      (when (seq content)
                        (.append answer ^String content)
                        (when on-text (on-text content)))
                      (recur (or (:usage event) usage) (or (:finish_reason choice) finish)))))))))
        (finally (future-cancel watch))))))

(defn completion-transport
  [{:keys [stream? endpoint model timeout-ms max-tokens api-key enable-thinking reasoning-effort thinking-token-budget temperature]
    :or {endpoint "http://127.0.0.1:18320/v1" model "qwen3.8-flash-next"
         timeout-ms (:timeout-ms sampling-defaults) max-tokens (:max-tokens sampling-defaults)
         temperature (:temperature sampling-defaults) enable-thinking (:enable-thinking sampling-defaults)}}]
  (when-not (and (string? endpoint) (string? model)
                 (pos-int? timeout-ms) (pos-int? max-tokens)
                 (number? temperature) (<= 0 temperature 2)
                 (or (nil? enable-thinking) (boolean? enable-thinking))
                 (or (nil? reasoning-effort) (#{"medium" "low" "xhigh"} reasoning-effort))
                 (or (nil? thinking-token-budget) (pos-int? thinking-token-budget)))
    (throw (ex-info "Invalid model transport configuration" {})))
  (fn [{:keys [text messages cancelled? on-text on-thinking]}]
    (when (cancelled?) (throw (InterruptedException. "Request cancelled")))
    (let [deadline (+ (System/nanoTime) (* 1000000 timeout-ms))
          client (-> (HttpClient/newBuilder)
                     (.version HttpClient$Version/HTTP_1_1)
                     (.connectTimeout (Duration/ofMillis timeout-ms)) .build)
          builder (-> (HttpRequest/newBuilder
                       (URI/create (str (str/replace endpoint #"/$" "") "/chat/completions")))
                      (.timeout (Duration/ofMillis timeout-ms))
                      (.header "Content-Type" "application/json")
                      (.POST (HttpRequest$BodyPublishers/ofString
                              (json/write-json (cond-> {:model model :stream (boolean stream?) :temperature temperature
                                                        :max_tokens max-tokens
                                                        :messages (or messages [{:role "user" :content text}])}
                                                 stream? (assoc :stream_options {:include_usage true})
                                                 (some? enable-thinking)
                                                 (assoc-in [:chat_template_kwargs :enable_thinking] enable-thinking)
                                                 (some? reasoning-effort)
                                                 (assoc-in [:chat_template_kwargs :reasoning_effort] reasoning-effort)
                                                 (some? thinking-token-budget)
                                                 (assoc :thinking_token_budget thinking-token-budget))))))
          _ (when (seq api-key) (.header builder "Authorization" (str "Bearer " api-key)))
          response (await-response!
                    (.sendAsync client (.build builder) (if stream? (HttpResponse$BodyHandlers/ofInputStream) (HttpResponse$BodyHandlers/ofString)))
                    cancelled?)]
      (when-not (= 200 (.statusCode response))
        (when stream? (.close (.body response)))
        ;; Do not publish provider bodies or credentials as diagnostic values.
        (throw (ex-info "Model HTTP request failed" {:status (.statusCode response)})))
      (if stream?
        (streamed-reply (.body response) cancelled? deadline on-text on-thinking)
        (let [body (json/read-json (.body response))
            choice (first (:choices body))
            message (:message choice)
            text (:content message)
            thinking (or (:reasoning_content message) (:reasoning message) "")]
        (when (or (:error body) (nil? choice)
                  (not (or (nil? text) (string? text))) (not (string? thinking)))
          (throw (ex-info "Malformed model response" {:model-diagnostic "Malformed model response"})))
        {:kind :reply :text (or text "") :thinking thinking
         :http-status (.statusCode response) :usage (:usage body)
         :finish-reason (or (:finish_reason choice) "unknown")
         :truncated? (= "length" (:finish_reason choice))})))))
