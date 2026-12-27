;; Rebuild the isolated continuation and the independent lease ledger.
;; Recorded time is an observation. Replay never waits for a real timer.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as runtime] '[observatory.allocation-trace :as trace]
         '[observatory.trace :as t] '[search.adapter :as search])

(defn parsed [line] (json/read-str line :key-fn keyword))

;; Reject the same source against the same prior without displacing the
;; accepted continuation. A rejected experiment must leave it callable.
(defn check-rejection! [prepared config prior {:keys [decision] :as event}]
  (let [pool (iso/pool 1 1)
        obs (:observations decision)]
    (try
      (let [sample {:source (a/recorded-source (:library config) event)
                    :prior prior :version (:turn obs) :allow-restart true :observations obs}
            result (a/propose! prepared pool sample)]
        (assert (and (seq (:error decision)) (= (:error decision) (:error result))
                     (not (contains? result :plan)))
                (select-keys result [:error :plan])))
      (finally (iso/shutdown! pool)))))

(defn check-opening! [prepared config entry events review?]
  ;; A mixed opening can propose once, after posting the private tools.
  ;; A rejected proposal must also fail on its own in a fresh evaluator.
  (let [after (rest (drop-while #(not= entry %) events))
        ;; A later review can revise the policy without being part of
        ;; the opening. Its own receipt and intent are checked separately.
        attempts (filter #(and (= "order" (:kind %)) (= "architect" (:role %))
                               (not (review? %)) (seq (:source %))) after)]
    (assert (= (count attempts) (if (:proposal entry) 1 0)))
    (when-let [{:keys [ready decision] :as event} (first attempts)]
      (let [observations (:observations decision)
            launches (filter #(= "launched" (:kind %)) (take-while #(not= "order" (:kind %)) after))]
        (assert (and (= event (first (filter #(= "order" (:kind %)) after)))
                     (= (:workers entry) (mapv :role launches))
                     (= ready (get-in observations [:roster :ready]))
                     (not-any? (set (:workers entry)) ready)))
        (when (= "invalid" (:status decision))
          (check-rejection! prepared config nil event))))))

;; A returning architect is an author only through a delivered consultation.
;; Walk its own journal, independently of interleaved worker events.
(defn revision? [by-id order]
  (let [prior #(by-id (:after %))
        receipt (prior order) intent (prior receipt) effect (prior intent)
        reply (prior effect) request (by-id (:request reply))
        path [request reply effect intent receipt order]]
    (and (every? #(= "architect" (:role %)) path)
         (= ["model_request" "model_reply" "effect" "intent" "receipt" "order"] (mapv :kind path))
         (= "consult" (:purpose request)) (= "accepted" (:status reply))
         (= (:lease request) (:lease reply)) (= "revise" (:action intent))
         (seq (:source order)))))

(defn rejected-author? [by-id order]
  ;; A failed opening has a receipt but no worker dispatch or revision intent.
  (let [[_ receipt effect reply context request :as path]
        (take 6 (iterate #(by-id (:after %)) order))]
    (and (= "invalid" (get-in order [:decision :status]))
         (string? (:source order))
         (every? #(= "architect" (:role %)) path)
         (= ["order" "receipt" "effect" "model_reply" "context" "model_request"] (mapv :kind path))
         (= "author" (:purpose request)) (= "accepted" (:status reply))
         (= (:id request) (:request context) (:request reply))
         (= (:lease request) (:lease reply)))))

(defn replay [prepared config folder]
  (let [events (mapv parsed (str/split-lines (slurp (io/file folder "events.jsonl"))))
        attempts (filterv #(= "order" (:kind %)) events)
        by-id (into {} (map (juxt :id identity)) events)
        review? (partial revision? by-id)
        direct (filterv #(= "direct" (:kind %)) events)
        rejected-opening? #(rejected-author? by-id %)
        ;; Consume and exhausted bypass the callback. A scheduled review
        ;; of existing requests can have zero remaining grants.
        orders (filterv #(= "scheduled" (get-in % [:decision :status])) attempts)
        ;; Group by the active order in journal order, even when two
        ;; decisions have equal timestamps.
        rejected (reduce (fn [groups event]
                           (case (get-in event [:decision :status])
                             "scheduled" (conj groups [])
                             "invalid" (if (and (= "architect" (:role event)) (not (review? event))
                                                (not (rejected-opening? event))) groups
                                           (update groups (dec (count groups)) conj event))
                             groups)) [] attempts)
        ledger (t/read-events (io/file folder "leases.jsonl"))
        grants (:grants config 24)
        final (trace/replay prepared ledger)
        pool (iso/pool 1 2)
        rebuilt (atom [])]
    (let [observed (filterv #(= "observed" (:action %)) ledger)]
      (assert (= (count attempts) (count observed)))
      (doseq [[event row] (map vector attempts observed)
              :when (= "exhausted" (get-in event [:decision :status]))]
        (assert (and (= 0 (:remaining row))
                     (= {:status "exhausted" :remaining 0} (:decision event))))))
    ;; A failed search is complete only with an explicit negative outcome.
    ;; Such a ledger must not contain a proof or a successful promotion.
    (let [unverified (filter #(= "unverified" (:kind %)) events)]
      (assert (if (:sealed final)
                (empty? unverified)
                (and (= 1 (count unverified)) (= "unverified" (:kind (peek events)))
                     (not-any? #(contains? #{"promoted" "verified"} (:kind %)) events)))))
    (assert (and (<= (count direct) 1)
                 (every? #(or (= "scheduled" (get-in % [:decision :status]))
                              (rejected-opening? %)
                              (and (= "invalid" (get-in % [:decision :status]))
                                   (or (review? %)
                                       (some #{(:role %)} (get-in % [:decision :observations :roster :authors])))
                                   (seq (:source %)))
                              (and (seq direct) (= "architect" (:role %))
                                   (= "invalid" (get-in % [:decision :status]))
                                   (or (and (= "" (:source %))
                                            (= "Invalid allocation source" (get-in % [:decision :error])))
                                       (and (:proposal (first direct)) (seq (:source %)))))
                              (and (contains? #{"consume" "exhausted"} (get-in % [:decision :status]))
                                   (nil? (:source %)))) attempts)
                 (empty? (:busy final)) (empty? (:draining final))
                 (pos-int? grants) (= grants (:remaining (first ledger)))
                 (= (:remaining final) (- grants (count (filter #(= "model_request" (:kind %)) events))))
                 (= (:initial config) (:source (first orders)))
                 (let [authors (mapv :role (remove review? (filter :source orders)))]
                   (if-let [entry (first direct)]
                     (and (= "architect" (:role entry)) (seq (:workers entry))
                          (= "goal" (first authors))
                          (every? (conj (set (:workers entry)) "architect") (rest authors)))
                     (or (contains? #{["goal" "architect"] ["goal" "architect" "left"]} authors)
                         (and (= ["goal"] authors) (not (:sealed final))
                              (some rejected-opening? attempts)
                              (every? #(= "architect" (:role %))
                                      (filter #(= "model_request" (:kind %)) events))))))))
    (try
      (when-let [entry (first direct)] (check-opening! prepared config entry events review?))
      (reduce
        (fn [author [i {:keys [source decision role] :as event}]]
          (let [observations (:observations decision)
                sample (assoc (if source
                                {:source (a/recorded-source (:library config) event) :prior (:retained author)}
                                (:callback author))
                              :version (:turn observations) :allow-restart true :observations observations)
                ;; Optionally check preparation and demand separately with
                ;; the existing per-query limits. Restoration receives no
                ;; current observation. Never fall back to a live model.
                _ (when (and (true? (:prepare-history config)) (nil? source)
                             (pos? i) (even? i))
                    (let [checkpoint (a/declaration-input prepared (:callback author))
                          start (System/nanoTime)]
                      (assert (iso/reserve! pool :history checkpoint))
                      (let [receipt @(get-in @pool [:idle 0 0 :restoring :job])]
                        (assert (nat-int? (:duration receipt)) [i "History preparation failed"])
                        (println "Prepared" i "boards" (count (:origin checkpoint))
                                 "ms" (quot (- (System/nanoTime) start) 1000000))
                        (flush))))
                result (a/propose! prepared pool sample)
                fields [:alarm :from-sample :await-idle :retained :trials :resample :restart :agenda :brief]]
            (assert (and (= "scheduled" (:status decision)) (= (:offer decision) (:plan result))
                         (:continuation result)
                         ;; Retained world actions contain keyword opcodes on
                         ;; the Lain side and strings in a JSON journal.
                         (= (select-keys decision fields)
                            (parsed (json/write-str (select-keys result fields)))))
                    [role i (:error result)])
            (when (false? (:reused result)) (swap! rebuilt conj i))
            (println i role (:reused result) (:alarm result) (get-in result [:plan :credits]))
            (flush)
            (let [current (runtime/next-author author sample result)]
              (doseq [failure (rejected i)]
                (check-rejection! prepared config (:retained current) failure))
              current)))
        {} (map-indexed vector orders))
      ;; A fresh source on a replacement evaluator starts a new plan.
      ;; Only a continuation needs reconstruction on that turn.
      (assert (= (filterv #(nil? (:source (orders %))) (range 2 (count orders) 2)) @rebuilt))
      (println (.getName (io/file folder)) (if (:sealed final) "verified" "unverified")
               (count orders) "orders" (count ledger)
               "leases, rebuilt at" @rebuilt)
      (flush)
      (finally (iso/shutdown! pool)))))

(try
  (let [[config-file & folders] *command-line-args*
        config (parsed (slurp config-file))
        prepared (a/prepare (search/prepare))]
    (assert (seq folders))
    (doseq [folder folders] (replay prepared config folder)))
  (finally (shutdown-agents)))
