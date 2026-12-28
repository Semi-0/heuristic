(ns observatory.allocation
  "Bind the trusted lease queries and the isolated author to the same observation version."
  (:require [clojure.java.io :as io]
            [observatory.isolate :as isolate]
            [search.adapter :as search]))

(defn- source [name] (slurp (io/resource (str "observatory/" name ".lain"))))

(defn prepare [library]
  (let [template (search/open-flow library (source "leases"))
        base (source "allocation")
        orders (str base "\n" (source "orders"))]
    {:decide (search/prepare-query template :next)
     :finish (search/prepare-query template :finish)
     :arrive (search/prepare-query template :arrive)
     :lost (search/prepare-query template :lost)
     :confirm (search/prepare-query template :confirm)
     :objective (search/prepare-query template :objective)
     :replay-verdict (search/prepare-query template :replay-verdict)
     :observe (search/prepare-query template :observe)
     :provider (search/prepare-query template :provider)
     :bootstrap (search/prepare-query template :bootstrap)
     :continue (search/prepare-query template :continue)
     :original-author base :order-author orders :author (str orders "\n" (source "outcomes"))}))

(defn for-version [prepared version]
  ;; Historical replays select a trusted library, never the text in the trace.
  (case version
    1 (assoc prepared :author (:original-author prepared))
    2 (assoc prepared :author (:order-author prepared))
    3 prepared
    (throw (ex-info "Unsupported allocation protocol" {}))))

(defn with-provider [prepared board {:keys [limit outside unresolved] :as provider}]
  (if (= provider (:provider board))
    board
    (do
      (when-not (and (= #{:limit :outside :unresolved} (set (keys provider)))
                     (every? integer? [limit outside unresolved])
                     (<= 1 limit 128) (<= 0 unresolved outside limit)
                     (<= (+ outside (count (:busy board))) limit)
                     (or (nil? (:provider board)) (= limit (get-in board [:provider :limit]))))
        (throw (ex-info "Invalid provider observation" {})))
      ((:provider prepared) {:board board :provider provider
                             :ceiling (:ceiling board (:capacity board))}))))

(defn names? [xs]
  (and (vector? xs) (<= (count xs) 128)
       (every? #(and (string? %) (<= 1 (count %) 128)) xs)))

(defn offer? [{:keys [team credits wake-ms] :as value}]
  (and (map? value) (= #{:team :credits :wake-ms} (set (keys (dissoc value :feedback-first :coverage))))
       (boolean? (:feedback-first value false))
       (or (not (contains? value :coverage)) (names? (:coverage value)))
       (names? team) (names? credits)
       (integer? wake-ms) (<= 0 wake-ms 7200000)))

(defn decide [{:keys [decide]} board {:keys [version plan]}]
  (if (and (integer? version) (offer? plan))
    (decide {:board board :offer plan :version version})
    {:status "invalid"}))

(defn finish [{:keys [finish]} board request]
  (finish {:board board :request request}))

(defn continue-turns [{:keys [continue]} board]
  (continue {:board board}))

(defn valid-restart? [{:keys [allow-restart origin observations]} reply]
  (or (not (contains? reply :restart))
      (and (true? allow-restart) (seq origin) (:roster observations) (seq (:timeline observations))
           (true? (:continuation reply)) (not (contains? reply :resample))
           (integer? (:restart reply)) (<= 0 (:restart reply) 65535))))

;; An author's optional display data goes only to the private order
;; receipt. Neither the lease machine nor the proof port consumes it.
(defn- agenda? [{:keys [tasks open reported] :as view} roster]
  (and (map? view) (= #{:tasks :open :reported} (set (keys view)))
       (vector? tasks) (<= 1 (count tasks) 32)
       (names? open) (names? reported)
       (let [workers (set (:authors roster))
             ids (mapv :id tasks)
             positions (zipmap ids (range))
             labels (into open reported)]
         (and (names? ids) (= (count positions) (count tasks))
              (= (count labels) (count (set labels))) (every? positions labels)
              (every? (fn [{:keys [worker needs brief owns id parent] :as row}]
                        (and (map? row)
                             (= #{:worker :needs :id :brief} (set (keys (dissoc row :owns :parent))))
                             (workers worker) (names? needs)
                             (every? #(< (positions % 32) (positions id)) needs)
                             (or (not (contains? row :parent))
                                 (and (< (positions id) (positions parent -1))
                                      (some #{id} (:needs (tasks (positions parent))))))
                             (or (not (contains? row :owns)) (names? owns))
                             (string? brief) (<= 1 (count brief) 512))) tasks)))
       (<= (count (pr-str view)) 8192)))

(defn- brief? [m observations]
  ;; Counted object grants can carry the text of the accepted declaration.
  ;; Keep the flat data contract and the original budget for older clients.
  (let [objects? (= 1 (:object-version observations))
        field? #(or (boolean? %)
                    (and (integer? %) (<= -9007199254740991 % 9007199254740991))
                    (and (string? %) (or objects? (<= (count %) 160))
                         (not (re-find #"[\p{Cc}]" %))))]
    (and (map? m) (<= 1 (count m) 12)
         (every? #(and (keyword? %) (nil? (namespace %))
                       (re-matches #"[a-z][a-z0-9-]{0,39}" (name %))) (keys m))
         (every? #(or (field? %) (and (vector? %) (<= (count %) 12) (every? field? %))) (vals m))
         (<= (count (pr-str m)) (if objects? 32768 1024)))))

(defn recorded-source
  "Reconstruct an author declaration using the original file boundaries.
   Legacy receipts used a single concatenated string."
  [library {:keys [source library_sha256] :as event}]
  (if (contains? event :library_sha256)
    (let [digest (.digest (java.security.MessageDigest/getInstance "SHA-256")
                          (.getBytes ^String library "UTF-8"))]
      (when-not (and (seq source) (= (format "%064x" (BigInteger. 1 digest)) library_sha256))
        (throw (ex-info "Recorded library differs from replay input" {})))
      [library source])
    (if (seq source) (str library "\n" source) source)))

(defn declaration-input
  "Pure inputs for loading a declaration and any accepted continuation.
   The next board, current grant and effects are deliberately absent."
  [{:keys [author]} {:keys [source prior origin]}]
  (when (or (and (string? source) (<= 1 (count source) (- 32767 (count author))))
            (and (vector? source) (= 2 (count source))
                 (every? #(and (string? %) (<= 1 (count %) 32768)) source)))
    {:plan (if (vector? source) (into [author] source) (str author "\n" source))
     :prior prior :origin origin}))

(defn- outputs? [rows credits {:keys [output-min output-max]}]
  (and (pos-int? output-min) (pos-int? output-max) (<= output-min output-max 131071)
       (names? credits) (vector? rows) (<= 1 (count rows) (count credits))
       (every? (fn [{:keys [role tokens] :as row}]
                 (and (map? row) (= #{:role :tokens} (set (keys row)))
                      ((set credits) role) (pos-int? tokens) (<= output-min tokens output-max)))
               rows)
       (apply distinct? (map :role rows))))

(defn proposal!
  "Only the isolated worker interprets source. Rebuild a captured callback
   from its ordered observation history if another request displaced it."
  [prepared query! {:keys [observations version allow-restart] :as sample}]
  (if-let [declaration (declaration-input prepared sample)]
    (try
      (let [query (cond-> (assoc declaration :observations observations :timed? true :allow-resample true)
                    allow-restart (assoc :allow-restart true))
            answer (query! query)
            plan (:plan answer)
            annotated? (and (map? plan) (contains? plan :agenda))
            alarm? (and (map? plan) (contains? plan :alarm))
            await? (and (map? plan) (contains? plan :await-idle))
            briefed? (and (map? plan) (contains? plan :brief))
            bounded? (and (map? plan) (contains? plan :outputs))
            guarded? (and (map? plan) (contains? plan :rescue))
            lease (if (map? plan) (dissoc plan :agenda :alarm :await-idle :brief :outputs :rescue) plan)]
        (cond
          (and guarded? (not (and (:allow-rescue sample) (true? (:continuation answer))
                                  (:roster observations) (seq (:timeline observations))
                                  (integer? (:rescue plan)) (<= 0 (:rescue plan) 65535))))
          {:version version :error "A rescue needs a continuation and an entry label from 0 to 65535"}
          (and bounded? (not (outputs? (:outputs plan) (:credits lease) observations)))
          {:version version :error "Expected distinct credited roles and output limits within the grant range"}
          (and briefed? (not (brief? (:brief plan) observations)))
          {:version version :error "Invalid worker brief"}
          (and alarm? (not (and (#{true :sample} (:alarm plan)) (true? (:continuation answer))
                                (seq (:timeline observations)) (:roster observations)
                                (pos-int? (:wake-ms plan)))))
          {:version version :error "A timer needs a timeline, a continuation and a positive delay"}
          (and await? (not (and alarm? (true? (:await-idle plan)))))
          {:version version :error "An idle wake needs an alarm and explicit true"}
          (and annotated? (not (agenda? (:agenda plan) (:roster observations))))
          {:version version :error "Invalid task description"}
          (and (offer? lease) (valid-restart? sample answer))
          (cond-> (assoc (select-keys answer [:retained :trials :basis :learned :continuation :resample :restart :reused :phases-ns])
                         :version version :plan lease)
            annotated? (assoc :agenda (:agenda plan))
            guarded? (assoc :rescue (:rescue plan))
            briefed? (assoc :brief (:brief plan))
            bounded? (assoc :outputs (:outputs plan))
            alarm? (assoc :alarm true)
            await? (assoc :await-idle true)
            (= :sample (:alarm plan)) (assoc :from-sample true))
          :else {:version version :error (or (:error answer) "Invalid allocation offer")}))
      (catch InterruptedException e (throw e))
      (catch Exception _ {:version version :error "Isolated allocation failed"}))
    {:version version :error "Invalid allocation source"}))

(defn propose! [prepared pool sample]
  (proposal! prepared #(:answer (isolate/pooled-query! pool %)) sample))
