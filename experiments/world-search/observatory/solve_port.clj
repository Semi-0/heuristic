(ns observatory.solve-port
  "An OpenSession with caller-owned effects. A grant names one model turn.
   The owner supplies private messages only after the grant is committed."
  (:require [observatory.allocation :as a]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote :as remote]
            [observatory.allocation-runtime :as runtime]
            [observatory.trace :as trace])
  (:import [java.util.concurrent Callable ExecutorService Future]))

(defn- require! [ok why]
  (when-not ok (throw (ex-info why {}))))

(defn open!
  [{:keys [prepared query! objective roles capacity remaining provider invoke abortable]}]
  (let [pending (atom {})
        withdrawing (when abortable (atom #{}))
        outputs (atom {})
        journal (trace/journal nil nil)
        prepare (fn [{:keys [request]}]
                  (let [p (promise)]
                    (swap! pending assoc request p)
                    p))
        transport (assoc (remote/->Remote
                           (fn [{:keys [payload request]} uuid]
                             ;; Reading the promise first ensures the order has committed.
                             (let [call @payload
                                   limit (get @outputs request)
                                   answer (invoke (cond-> call limit (assoc :output limit)) uuid)]
                               (require! (and (= :reply (:kind answer))
                                              (or (#{"stop" "length" "tool_calls" "content_filter"}
                                                   (:finish-reason answer))
                                                  (and withdrawing (= "abort" (:finish-reason answer))
                                                       (contains? @withdrawing request))))
                                         "No terminal provider reply")
                               {:result answer :at (System/nanoTime)}))
                           false)
                         :pool provider)
        rt (runtime/open! prepared {:roles roles :capacity capacity :remaining remaining
                                    :objective objective :prepare-issue prepare}
                          transport journal)]
    {:rt rt :pending pending :outputs outputs :preparing (atom {}) :rescue (atom nil)
     :withdrawing withdrawing
     :query! query! :ledger (:events journal) :offset (atom 0)}))

(defn events! [{:keys [ledger offset]}]
  (let [all @ledger [start _] (reset-vals! offset (count all))]
    (subvec all start)))

(defn owner-reply!
  "Pass cancellations to the trusted owner separately from the public ledger.
   The lease stays live until the original stream delivers terminal evidence."
  [result {:keys [rt withdrawing] :as session}]
  (let [cancel (or (:cancel result) (get-in result [:verification :cancel]))
        out (assoc result :ledger (events! session))]
    (if (and withdrawing (seq cancel))
      (do
        (swap! withdrawing into cancel)
        (assoc out :withdraw-requests (mapv #(pool/owned-id (:session rt) %) cancel)))
      out)))

(defn- handoff! [promise {:keys [turn id] :as call} {:keys [context messages challenge invitation]}]
  (if (= :ready (:status context))
    (do (deliver promise
          (cond-> (assoc (select-keys call [:id :deadline]) :messages messages)
            invitation (assoc :invitation invitation :claimed (atom false))
            (or (true? (:view turn)) (true? (:author context)))
            (assoc :view {:subject (:subject turn) :challenge challenge
                          :version (:version context) :id id})))
        {:started id :context context})
    {:context context}))

(defn- counted-start!
  [{:keys [rt turns preparing executor outputs]} p lease {:keys [turn id prepare collect] :as call}]
  (let [reader (second lease)
        board @(:board rt)
        {:keys [original job]} (get @preparing lease)]
    (require! (not (some #{lease} (:draining board))) "Withdrawn grant")
    (if collect
      (do
        (require! (and job (= id (:id original)) (not turn) (not prepare)
                       (.isDone ^Future job)) "No matching prepared turn")
        (swap! preparing dissoc lease)
        (let [commit (.get ^Future job)
              valid? (and (= (:remaining board) (get-in original [:turn :remaining]))
                          (< (System/currentTimeMillis) (:deadline original)))
              result ((:publish turns) reader (:turn original)
                      #(assoc-in (if valid? (commit) {:context {:status :stale}})
                                 [:context :background] true))]
          (handoff! p original result)))
      (do
        (require! (and (nil? job) (map? turn) (not (contains? call :messages)))
                  "Counted turn required or already preparing")
        (require! (not (contains? turn :output)) "Only a grant can set the output limit")
        (let [limit (get @outputs lease)
              input (cond-> (assoc turn :remaining (:remaining board)) limit (assoc :output limit))]
          (if prepare
            (let [compute ((:snapshot turns) reader input)
                  work (bound-fn [] (compute))
                  task (.submit ^ExecutorService executor ^Callable work)]
              (swap! preparing assoc lease {:original (assoc call :turn input) :job task})
              {:preparing id})
            (handoff! p call ((:compose turns) reader input))))))))

(defn- delegate! [{:keys [pending turns rt preparing outputs]} p lease {:keys [review id] :as call}]
  (let [origin (get @pending review)
        input (when (and origin (realized? origin)) @origin)
        limit (get @outputs lease)
        {:keys [reviewer reader subject version] :as offer} (:invitation input)]
    (require! (and turns offer (= (second lease) reviewer) (= (second review) reader)
                   (not (some (set (:draining @(:board rt))) [review lease]))
                   (not (contains? @preparing lease))
                   (= #{:id :review} (set (keys call))) (not= id (:id input))
                   (compare-and-set! (:claimed input) false true))
              "Review must use the named reader's current invitation")
    (let [packet ((:delegate turns) (cond-> offer limit (assoc :output limit)) id)]
      (deliver p {:id id :deadline (:deadline input) :messages (:messages packet)
                  :view {:id id :reader reader :subject subject :version version
                         :delegated true :challenge (:challenge packet)}})
      {:started id :context (:context packet)})))

(defn start! [{:keys [pending turns] :as session} lease call]
  (let [p (get @pending lease)]
    (require! (and p (not (realized? p)) (string? (:id call)) (not (contains? call :output)))
              "Missing, spent or modified grant")
    (cond
      (:review call) (delegate! session p lease call)
      turns (counted-start! session p lease call)
      :else
      (do
        (require! (not (:turn call)) "Missing counted turn boundary")
        (deliver p call)
        {:started (:id call)}))))

(defn propose!
  "Sample a pure Lain effect policy or its continuation. The existing worker
   owns the closure. The result is a proposal, never a grant or a receipt."
  [{:keys [query!]} {:keys [source observations origin]}]
  (require! (and query! (string? source) (<= 1 (count source) 32767)
                 (map? observations)
                 (or (nil? origin) (and (vector? origin) (<= 1 (count origin) 32))))
            "Invalid policy sample")
  (let [answer (query! {:plan source :observations observations :origin origin
                        :timed? true :allow-resample true})]
    (if (map? (:plan answer))
      (select-keys answer [:plan :continuation :reused :resample :phases-ns])
      {:error "Unresolved effect policy"})))

(defn schedule!
  "Only the isolated worker executes the supplied strategy. Observations
   may wake it or supply a revision relative to the retained Situation."
  [{:keys [rt query! outputs rescue]} {:keys [ready protected withdrawn source observations external recover]}]
  (require! (not (contains? observations :resume-at)) "Reserved continuation label")
  (when (some? recover)
    (require! (and (true? recover) (nil? source) rescue (:failed @rescue))
              "No rejected continuation to recover"))
  (when (and rescue (:failed @rescue) (not recover) (nil? source))
    (throw (ex-info "Cannot repeat a failed wake before recovery or revision" {})))
  (when external (pool/observe-external! (get-in rt [:session :pool]) external))
  (let [prepared (:prepared rt)
        board (runtime/observe! rt ready (or protected []) (or withdrawn [])
                                (.size ^java.util.concurrent.LinkedBlockingQueue (:completed rt)))
        {:keys [roles busy draining]} board
        ;; Keep optional advice out of workspace selection and ordinary width
        ;; calculations. Both roles still go through the same lease ledger.
        advisors (set (get-in observations [:roster :consultants]))
        roster (cond-> (assoc (:roster observations)
                              :ready (filterv (complement advisors) (:ready board))
                              :withdrawn (:withdrawn board)
                              :running (mapv :role (remove (comp (set draining) :request) busy)))
                 (seq advisors) (assoc :consultants (filterv advisors (:ready board))))
        facts (assoc observations :roster roster :turn (inc (:version board)))]
    (cond
      (:stranded board) {:status "unconfirmed"}
      (and (nil? source) (:consume board)) {:status "consume"}
      (:exhausted board) {:status "exhausted" :remaining 0}
      :else
      (let [current (runtime/sample rt source facts)
            ;; Recovery is another isolated declaration, with the same
            ;; lease tests as every other offer. Never resume the bad wake.
            label (when rescue (:label @rescue))
            sample (cond-> (assoc current :allow-restart true :allow-rescue (boolean rescue))
                     recover (dissoc :origin)
                     recover (assoc :prior (:retained @(:author rt)))
                     recover (assoc-in [:observations :resume-at] label))
            reply (a/proposal! prepared query! sample)
            valid? (and (:continuation reply)
                        (not (contains? reply :learned)) (not (contains? reply :basis))
                        (or (not (contains? reply :trials))
                            (and (vector? (:trials reply)) (<= 1 (count (:trials reply)) 12)
                                 (every? #(and (a/names? %) (every? (set roles) %)) (:trials reply)))))
            result (runtime/submit! rt sample (if valid? reply (dissoc reply :plan)))
            failed? (and (= "invalid" (:status result)) (nil? source) (not recover)
                         (some? label) (seq (:origin current)))
            caps (into {} (map (juxt :role :tokens) (:outputs reply)))]
        (when rescue
          (cond
            (= "scheduled" (:status result))
            (reset! rescue (when (contains? reply :rescue) {:label (:rescue reply)}))
            failed? (swap! rescue assoc :failed true)
            recover (reset! rescue nil)))
        (when (and (seq caps) (= "scheduled" (:status result)))
          (doseq [{:keys [request role]} (:issued result) :when (caps role)]
            (swap! outputs assoc request (caps role))))
        (merge (select-keys result [:status :issued :idle :waiting :wake-ms :cancel])
               (select-keys reply [:retained :phases-ns :reused :resample :restart :trials])
               {:remaining (:remaining @(:board rt)) :observations (:observations sample)}
               (when failed? {:recoverable label})
               (when recover {:reentry label})
               (if (= "scheduled" (:status result))
                 (merge {:offer (:plan reply)} (select-keys reply [:agenda :alarm :from-sample :await-idle
                                                                  :brief :outputs :rescue]))
                 {:error (or (:error reply) "Invalid order or missing continuation")}))))))

(defn poll! [{:keys [rt pending turns preparing outputs withdrawing]}]
  ;; A withdrawn stream drains to terminal evidence before retirement.
  ;; The runtime suppresses its obsolete payload even if it raced the stop.
  (loop [batch []]
    (if-let [{:keys [status request value]} (runtime/receive! rt 0)]
      (if (= "wake" status)
        {:ready batch :wake true}
        (let [p (get @pending request)]
          (require! (and p (realized? p)) "Receipt for unknown grant")
          (swap! pending dissoc request)
          (when withdrawing (swap! withdrawing disj request))
          (swap! outputs dissoc request)
          (when-let [view (:view @p)]
            (let [reader (:reader view (second request))]
              (cond
                (= "accepted" status) ((:offer turns) reader view (:result value))
                (:delegated view) ((:retire turns) reader view))))
          (recur (conj batch
                       (cond-> {:id (:id @p) :lease request :status status}
                         (get-in @p [:view :challenge]) (assoc :author true)
                         (= "accepted" status)
                         (assoc :result (:result value) :queue-ns (- (System/nanoTime) (:at value))))))))
      (let [alarm (when (empty? batch) (runtime/take-timer! rt))]
        (cond-> {:ready batch}
          alarm (assoc :alarm alarm)
          (seq @preparing)
          (assoc :prepared (vec (for [[_ {:keys [job original]}] @preparing
                                      :when (.isDone ^Future job)]
                                  (:id original)))))))))

(defn verify! [{:keys [rt turns]}]
  (let [result (runtime/check-goal! rt)]
    (require! (= "verified" (:status result)) "Missing objective witness")
    (when-let [observe (:verified turns)] (observe (:premise-count result)))
    (select-keys result [:status :premise-count :cancel])))

(defn close! [{:keys [rt turns preparing]}]
  ;; Only the entire session can interrupt streams. Detached calls stay
  ;; unresolved in the provider pool. Never recycle their slots on timeout.
  (doseq [[_ {:keys [job]}] (first (reset-vals! preparing {}))]
    (.cancel ^Future job true))
  (try (runtime/close! (assoc-in rt [:invoke :interruptible?] true))
       (finally (when-let [observe (:closed turns)] (observe)))))
