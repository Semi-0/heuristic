(ns lain-harness.completion
  "Bounded HTTP transport for the model IO experiment. No compiler state."
  (:require [clojure.string :as str]
            [graph.json :as json]
            [lain-harness.model-trace :as trace]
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

(def sampling-defaults {:temperature 1.0 :enable-thinking true :max-tokens 12288 :timeout-ms 7200000})

(defn- tool-fragment [calls {:keys [index type id function]}]
  ;; A provider may interleave argument deltas from several calls. Retain parts
  ;; separately until the stream ends. A prefix is never an executable action.
  (when-not (and (nat-int? index) (or (nil? type) (= type "function"))
                 (or (nil? function) (map? function))
                 (every? #(or (nil? %) (string? %)) [id (:name function) (:arguments function)]))
    (throw (ex-info "Malformed tool fragment" {:model-diagnostic "Malformed tool fragment"})))
  (-> calls
      (update-in [index :id] str id)
      (update-in [index :name] str (:name function))
      (update-in [index :parts] (fnil conj []) (:arguments function))))

(defn- assembled-calls [calls]
  (mapv (fn [[i {:keys [id name parts]}]]
          {:index i :id id :type "function"
           :function {:name name :arguments (str/join parts)}})
        calls))

(defn- streamed-reply [body cancelled? deadline on-text on-thinking on-tool decode]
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
          (loop [usage nil finish nil calls (sorted-map)]
            (when (cancelled?) (throw (InterruptedException. "Request cancelled")))
            (when (>= (System/nanoTime) deadline) (throw (ex-info "Model stream timed out" {:model-diagnostic "Model stream timed out"})))
            (let [line (.readLine reader)]
              (when (nil? line) (throw (ex-info "Incomplete model stream" {:model-diagnostic "Incomplete model stream"})))
              (if-not (str/starts-with? line "data:")
                (recur usage finish calls)
                (let [payload (str/trim (subs line 5))]
                  (if (= "[DONE]" payload)
                    (if finish
                      (cond-> {:kind :reply :text (str answer) :thinking (str thinking) :http-status 200
                               :usage usage :finish-reason finish :truncated? (= finish "length")}
                        (seq calls) (assoc :tool-calls (assembled-calls calls)))
                      (throw (ex-info "Missing stream finish reason" {:model-diagnostic "Missing stream finish reason"})))
                    (let [event (decode payload)
                          choice (first (:choices event))
                          delta (:delta choice)
                          content (:content delta)
                          fragments (:tool_calls delta)
                          reasoning (or (:reasoning_content delta) (:reasoning delta))]
                      (when (or (:error event) (not (sequential? (:choices event)))
                                (and (some? fragments) (not (vector? fragments)))
                                (and content (not (string? content)))
                                (and reasoning (not (string? reasoning))))
                        (throw (ex-info "Malformed model stream" {:model-diagnostic "Malformed model stream"})))
                      (when (seq reasoning)
                        (.append thinking ^String reasoning)
                        (when on-thinking (on-thinking reasoning)))
                      (when (seq content)
                        (.append answer ^String content)
                        (when on-text (on-text content)))
                      (when (and on-tool (seq fragments)) (on-tool fragments))
                      (recur (or (:usage event) usage) (or (:finish_reason choice) finish)
                             (reduce tool-fragment calls fragments)))))))))
        (finally (future-cancel watch))))))

(defn- read-http-reply [response stream? cancelled? deadline on-text on-thinking on-tool decode]
  (when-not (= 200 (.statusCode response))
    (when stream? (.close (.body response)))
    (throw (ex-info "Model HTTP request failed" {:status (.statusCode response)})))
  (if stream?
    (streamed-reply (.body response) cancelled? deadline on-text on-thinking on-tool decode)
    (let [body (decode (.body response))
          choice (first (:choices body))
          message (:message choice)
          text (:content message)
          thinking (or (:reasoning_content message) (:reasoning message) "")]
      (when (or (:error body) (nil? choice)
                (not (or (nil? text) (string? text))) (not (string? thinking)))
        (throw (ex-info "Malformed model response" {:model-diagnostic "Malformed model response"})))
      (cond-> {:kind :reply :text (or text "") :thinking thinking
               :http-status (.statusCode response) :usage (:usage body)
               :finish-reason (or (:finish_reason choice) "unknown")
               :truncated? (= "length" (:finish_reason choice))}
        (seq (:tool_calls message))
        (assoc :tool-calls (mapv #(assoc %2 :index %1) (range) (:tool_calls message)))))))

(defn completion-transport
  [{:keys [stream? endpoint model timeout-ms max-tokens api-key enable-thinking reasoning-effort thinking-token-budget temperature
           tools decode-response]
    :or {endpoint "http://127.0.0.1:18320/v1" model "qwen3.8-flash-next"
         timeout-ms (:timeout-ms sampling-defaults) max-tokens (:max-tokens sampling-defaults)
         decode-response json/read-json
         reasoning-effort "xhigh" temperature (:temperature sampling-defaults) enable-thinking (:enable-thinking sampling-defaults)}}]
  (when-not (and (string? endpoint) (string? model)
                 (pos-int? timeout-ms) (pos-int? max-tokens) (fn? decode-response)
                 (or (nil? tools) (and (vector? tools) (seq tools) (every? map? tools)))
                 (number? temperature) (<= 0 temperature 2)
                 (or (nil? enable-thinking) (boolean? enable-thinking))
                 (or (nil? reasoning-effort) (#{"medium" "low" "xhigh"} reasoning-effort))
                 (or (nil? thinking-token-budget) (pos-int? thinking-token-budget)))
    (throw (ex-info "Invalid model transport configuration" {})))
  (fn [{:keys [id text messages cancelled? on-text on-thinking on-tool deadline-at-ms request-uuid]}]
    (when (cancelled?) (throw (InterruptedException. "Request cancelled")))
    (let [timeout-ms (if deadline-at-ms (min timeout-ms (- deadline-at-ms (System/currentTimeMillis))) timeout-ms)
          _ (when-not (pos? timeout-ms) (throw (ex-info "Agent assignment reached its deadline" {:reason "task-deadline"})))
          deadline (+ (System/nanoTime) (* 1000000 timeout-ms))
          client (-> (HttpClient/newBuilder)
                     (.version HttpClient$Version/HTTP_1_1)
                     (.connectTimeout (Duration/ofMillis timeout-ms)) .build)
          body (cond-> {:model model :stream (boolean stream?) :temperature temperature
                        :max_tokens max-tokens :messages (or messages [{:role "user" :content text}])}
                 stream? (assoc :stream_options {:include_usage true})
                 tools (assoc :tools tools :tool_choice "auto")
                 (some? enable-thinking) (assoc-in [:chat_template_kwargs :enable_thinking] enable-thinking)
                 (and enable-thinking reasoning-effort) (assoc-in [:chat_template_kwargs :reasoning_effort] reasoning-effort)
                 thinking-token-budget (assoc :thinking_token_budget thinking-token-budget))
          builder (-> (HttpRequest/newBuilder
                       (URI/create (str (str/replace endpoint #"/$" "") "/chat/completions")))
                      (.timeout (Duration/ofMillis timeout-ms))
                      (.header "Content-Type" "application/json")
                      (.POST (HttpRequest$BodyPublishers/ofString (json/write-json body))))
          handler (if stream? (HttpResponse$BodyHandlers/ofInputStream) (HttpResponse$BodyHandlers/ofString))]
      (when request-uuid
        (when-not (uuid? request-uuid) (throw (ex-info "Expected a request UUID" {})))
        (.header builder "X-Request-Id" (str request-uuid)))
      (when (seq api-key) (.header builder "Authorization" (str "Bearer " api-key)))
      (trace/observe! id body timeout-ms
                      (fn []
                        (let [response (await-response! (.sendAsync client (.build builder) handler) cancelled?)]
                          (read-http-reply response stream? cancelled? deadline on-text on-thinking on-tool decode-response)))))))
