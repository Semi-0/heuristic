(ns observatory.allocation-runtime
  "Single-owner effect boundary for a solve. A transport invocation owns a
   physical slot until it returns, including any cancellation acknowledgement."
  (:require [observatory.allocation :as a]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote :as remote]
            [observatory.allocation-trace :as public]
            [search.live :as live])
  (:import [java.util.concurrent LinkedBlockingQueue TimeUnit]))

(defn- check-owner! [{:keys [owner closed]}]
  (when (or @closed (not (identical? owner (Thread/currentThread))))
    (throw (ex-info "Expected the open solve's owner thread" {}))))

(defn- emit! [{:keys [journal]} action board result input]
  (when journal
    ((:emit journal) :allocation (public/project action board result input))))

(defn open!
  "Use a local callback that owns all child work until exit, or a Remote
   transport whose provider evidence can arrive after client exit."
  [prepared {:keys [roles capacity remaining objective prepare-issue callback]} invoke journal]
  (when-not (and (a/names? roles) (seq roles) (= roles (vec (distinct roles)))
                 (integer? capacity) (<= 1 capacity 128)
                 (integer? remaining) (<= 0 remaining 9007199254740991))
    (throw (ex-info "Invalid resource limits" {})))
  (let [board {:version 0 :capacity capacity :remaining remaining :roles roles
               :ready roles :protected [] :withdrawn [] :busy [] :draining [] :unconfirmed [] :sealed false}
        rt {:prepared prepared :journal journal :invoke invoke :board (atom board) :objective objective
            :session (when (and (remote/remote? invoke) (:pool invoke)) (pool/session (:pool invoke)))
            :owner (Thread/currentThread) :closed (atom false) :threads (atom {}) :held (atom {})
            :prepare-issue prepare-issue :completed (LinkedBlockingQueue.)
            :author (atom (if callback {:callback callback} {})) :wake-at (atom nil)}]
    (emit! rt "open" board nil nil)
    rt))

(defn- worker [{:keys [invoke completed session reservations]} {:keys [request] :as issue}]
  (when (and session (not (get reservations request)))
    (throw (ex-info "No provider reservation for issued request" {})))
  (doto (Thread.
          ^Runnable
          (fn []
            (let [id (when (remote/remote? invoke) (or (get reservations request) (random-uuid)))
                  answer (volatile! (if id {:unconfirmed (str id)} {:error :failed}))]
              (try
                (vreset! answer {:value (if id ((:invoke invoke) issue id) (invoke issue))})
                (catch InterruptedException _ (when-not id (vreset! answer {:error :interrupted})))
                (catch Exception _ nil)
                (finally
                  (.add completed [request @answer])
                  (when session (pool/signal! session))))))
          "allocation-transport")
    (.setDaemon true)))

(defn- request-stop! [{:keys [invoke]} ^Thread thread]
  ;; A plain HTTP endpoint can still give us a terminal response if
  ;; we keep reading. The ledger suppresses the obsolete payload.
  (when (or (not (remote/remote? invoke)) (:interruptible? invoke))
    (.interrupt thread)))

(defn- apply-effects! [{:keys [threads held] :as rt} action {:keys [board issued cancel] :as result} input]
  (let [active (into (set (keys @threads)) (vals @held))
        new-ids (mapv :request issued)]
    (when-not (and (= (set (vals @held)) (set (:unconfirmed board)))
                   (= (+ (count @threads) (count @held) (count new-ids)) (count (:busy board)))
                   (<= (count (:busy board)) (:capacity board))
                   (= (into active new-ids) (set (map :request (:busy board))))
                   (every? @threads cancel) (<= 0 (:remaining board)))
      (throw (ex-info "Transport and lease ledger disagree" {})))
    (reset! (:board rt) board)
    (when-let [announce (:on-schedule rt)] (announce result))
    (doseq [id cancel] (request-stop! rt (get @threads id)))
    (doseq [issue issued]
      ;; Bind a live ticket on the owner thread only after Lain grants
      ;; this turn. Private inputs never enter the board or projection.
      (let [payload (if-let [prepare (:prepare-issue rt)]
                      (assoc issue :payload (prepare issue)) issue)
            thread (worker rt payload)]
        (swap! threads assoc (:request issue) thread)
        (.start thread)))
    (emit! rt action board result input)
    result))

(defn observe!
  "Publish the next evidence boundary, including ready and protected roles."
  ([rt ready protected] (observe! rt ready protected []))
  ([rt ready protected withdrawn] (observe! rt ready protected withdrawn 0))
  ([{:keys [prepared board] :as rt} ready protected withdrawn queued-count]
   (check-owner! rt)
   (when-not (and (nat-int? queued-count) (<= queued-count (count (:busy @board)))
                  (every? a/names? [ready protected withdrawn])
                  (every? (set (:roles @board)) (concat ready protected withdrawn)))
     (throw (ex-info "Unknown worker" {})))
   (let [next-board ((:observe prepared) {:board @board :ready ready :protected protected
                                          :withdrawn withdrawn :queued-count queued-count})]
     (reset! board next-board)
     (emit! rt "observed" next-board nil {:queued-count queued-count :eligible ready})
     next-board)))

(defn check-goal!
  "Read the bound OpenSession. Author replies have no access to this
   operation. The caller retains ownership of the session."
  [{:keys [board prepared objective wake-at] :as rt}]
  (check-owner! rt)
  (when-not objective (throw (ex-info "No objective attached" {})))
  (let [{:keys [owner run target]} objective
        {:keys [machine version]} (live/state owner run)
        result ((:objective prepared) {:board @board :machine machine :target target})]
    (if (:board result)
      (do
        (reset! wake-at nil)
        (apply-effects! rt (:status result) result
                        {:premise-count (:premise-count result) :proof-version version}))
      result)))

(defn- supply [{:keys [session replay-provider]}]
  (if session (pool/snapshot session) (when replay-provider (replay-provider))))

(defn- reserve [{:keys [session] :as rt} provider result]
  (if (and session (:board result))
    (let [ids (into {} (map (fn [{:keys [request]}] [request (random-uuid)])) (:issued result))]
      (when (pool/reserve! session provider ids)
        (assoc rt :reservations ids)))
    rt))

(defn sample
  "Capture the inputs before invoking the isolated author. Pass nil as
   source to wake the current callback, or new code to revise its winner."
  [{:keys [author board] :as rt} source facts]
  (check-owner! rt)
  (let [provider (supply rt)
        current (a/with-provider (:prepared rt) @board provider)
        {:keys [version remaining capacity busy draining unconfirmed]} current
        context (if (some? source) {:source source :prior (:retained @author)}
                  (:callback @author))]
    ;; Local monotonic time only. Neither the child nor a restored
    ;; continuation can supply a timestamp for a new observation.
    (cond-> (assoc context :version version :sampled-at-ns (System/nanoTime)
                   :observations (cond-> (assoc facts :remaining remaining :capacity capacity
                                                :busy (count busy) :draining (count draining)
                                                :unconfirmed (count unconfirmed))
                                   provider (assoc :ceiling (:ceiling current) :provider-limit (:limit provider)
                                                   :outside (:outside provider) :unresolved (:unresolved provider))))
      provider (assoc :provider provider))))

(defn next-author
  "Advance only an accepted callback. A Lain restart keeps the declaration,
   latest retained Situation and a new observation base, without old wakes."
  [author sample reply]
  (let [retained (or (:retained reply) (:retained author))
        {:keys [source origin observations]} sample]
    {:retained retained
     :callback (when (:continuation reply)
                 (if (contains? reply :restart)
                   {:source source :prior retained
                    :origin [(assoc observations :resume-at (:restart reply))]}
                   (assoc (select-keys sample [:source :prior])
                          :origin (cond-> (vec origin)
                                    (not (:resample reply)) (conj observations)))))}))

(defn submit!
  "Only accept the next continuation and retained strategy on a valid,
   current decision. A displaced author cannot publish a stale winner."
  [{:keys [prepared board author] :as rt} sample reply]
  (check-owner! rt)
  (let [provider (:provider sample)
        proposal (if (and (= (:version sample) (:version reply) (:version @board))
                          (= provider (supply rt)))
                   (if (and (a/valid-restart? sample reply)
                            (or (not (:from-sample reply))
                                (and (:alarm reply) (integer? (:sampled-at-ns sample)))))
                     (a/decide prepared (a/with-provider prepared @board provider) reply)
                     {:status "invalid"})
                   {:status "stale"})
        reserved (reserve rt provider proposal)
        result (if reserved proposal {:status "stale"})
        action (:status result)]
    (if (:board result)
      (do
        ;; A delay measured on a sampled board already includes policy
        ;; evaluation. An ordinary relative timer starts on acceptance.
        (let [base (if (:from-sample reply) (:sampled-at-ns sample) (System/nanoTime))]
          (reset! (:wake-at rt) (+ base (* 1000000 (:wake-ms result)))))
        (apply-effects! reserved action result
                        {:plan (:plan reply) :observations (:observations sample)
                         :wake (boolean (:origin sample))})
        (reset! author (cond-> (next-author @author sample reply)
                         (:alarm reply) (assoc :alarm {:turn (:version (:board result))
                                                       :delay (:wake-ms result)}))))
      (emit! rt action @board result nil))
    result))

(defn continue! [{:keys [prepared board] :as rt}]
  (check-owner! rt)
  (when-not (:offer @board) (throw (ex-info "No accepted offer" {})))
  (let [provider (supply rt)
        result (a/continue-turns prepared (a/with-provider prepared @board provider))]
    (if-let [reserved (reserve rt provider result)]
      (apply-effects! reserved "continued" result nil)
      (do (emit! rt "stale" @board nil nil) {:status "stale"}))))

(defn- settle! [{:keys [completed threads prepared board] :as rt} message]
  (when-let [[request answer] message]
    (try
      (.join ^Thread (get @threads request))
      (catch InterruptedException e (.add completed message) (throw e)))
    (let [id (:unconfirmed answer)
          query (if id (:lost prepared) (:arrive prepared))
          receipt (query {:board @board :request request})]
      (swap! threads dissoc request)
      (when id (swap! (:held rt) assoc id request))
      (when (and (:session rt) (not id))
        (pool/release! (:session rt) request))
      (apply-effects! rt (:status receipt) receipt request)
      (cond-> (assoc receipt :request request)
        id (assoc :request-id id)
        (= "accepted" (:status receipt)) (merge answer)))))

(defn- wake! [{:keys [board] :as rt}]
  (emit! rt "wake" @board nil nil)
  {:status "wake" :board @board})

(defn take-timer!
  "Nonblocking, one-shot access to the accepted offer's clock. A timer
   observes the board without settling, cancelling or issuing any lease."
  [{:keys [author wake-at completed] :as rt}]
  (check-owner! rt)
  (when-let [alarm (:alarm @author)]
    (when-let [at @wake-at]
      (when (and (<= at (System/nanoTime)) (.isEmpty ^LinkedBlockingQueue completed))
        (reset! wake-at nil)
        (wake! rt)
        alarm))))

(declare confirm!)

(defn reported? [{:keys [session held]}]
  (boolean (and session (pool/reported session @held))))

(defn- settle-report! [rt id]
  (when-let [request (get @(:held rt) id)]
    (let [result (confirm! rt {:request-id id :state "released"})]
      (assoc result :status "confirmed" :request request))))

(defn- poll! [{:keys [completed session board] :as rt} timeout ^TimeUnit unit]
  (check-owner! rt)
  (if session
    (case (pool/wait! session (when-not (:sealed @board) (:provider @board))
                      #(or (not (.isEmpty completed)) (reported? rt)) (.toNanos unit timeout))
      :ready (if-let [message (.poll completed)] (settle! rt message)
               (settle-report! rt (pool/reported session @(:held rt))))
      :changed (wake! rt)
      :timeout nil)
    (settle! rt (.poll completed timeout unit))))

(defn replay-arrival!
  "Recorded local transports only. Reproduce the input order while still
   checking the actual lease, completion and trusted receipt."
  [{:keys [threads completed held board] :as rt} {:keys [request outcome]}]
  (check-owner! rt)
  (when (or (remote/remote? (:invoke rt)) (not (:replay-provider rt)))
    (throw (ex-info "Replay requires a recorded local transport" {})))
  (cond
    (nil? request) (wake! rt)
    (= "confirmed" outcome)
    (settle-report! rt (some (fn [[id token]] (when (= token request) id)) @held))
    :else
    (when-let [^Thread thread (get @threads request)]
      (.join thread 5000)
      (when-let [message (some #(when (= request (first %)) %) completed)]
        (.remove completed message)
        ;; Loss is an external input. Private UUIDs are absent from tapes.
        ;; Re-run the Lain loss transition with a solve-local stand-in.
        (if (= "unconfirmed" outcome)
          (when (:provider @board) (settle! rt [request {:unconfirmed (str (random-uuid))}]))
          (settle! rt message))))))

(defn confirm!
  "Feed only trusted, terminal provider evidence. Acknowledging a stop
   request, a different solve's receipt or a duplicate cannot free a slot."
  [{:keys [prepared board held] :as rt} {:keys [request-id state]}]
  (check-owner! rt)
  (if-let [request (when (= state "released") (get @held request-id))]
    (let [result ((:confirm prepared) {:board @board :request request})]
      (when-not (= "retired" (:status result))
        (throw (ex-info "Provider receipt and lease ledger disagree" {})))
      (swap! held dissoc request-id)
      (when (:session rt) (pool/release! (:session rt) request))
      (apply-effects! rt "confirmed" result request))
    {:status "stale"}))

(defn receive!
  "Wait for a receipt or the authored wake deadline. An explicit poll
   interval returns nil on timeout. Neither timeout releases a slot."
  ([{:keys [board wake-at] :as rt}]
   (check-owner! rt)
   (cond
     (:sealed @board) (poll! rt 0 TimeUnit/NANOSECONDS)
     @wake-at (or (poll! rt (max 0 (- @wake-at (System/nanoTime))) TimeUnit/NANOSECONDS)
                  (wake! rt))
     :else (throw (ex-info "No accepted offer" {}))))
  ([rt timeout-ms] (poll! rt timeout-ms TimeUnit/MILLISECONDS)))

(defn close! [{:keys [threads closed completed held session] :as rt}]
  (check-owner! rt)
  (reset! closed true)
  (doseq [t (vals @threads)] (request-stop! rt t))
  ;; Finish the handoff even if the owner itself is interrupted. Never
  ;; run another turn by settling a receipt during shutdown.
  (let [interrupted (volatile! false)]
    (doseq [^Thread t (vals @threads)]
      (while (.isAlive t)
        (try (.join t) (catch InterruptedException _ (vreset! interrupted true)))))
    (let [unsettled (into (vec (keys @held)) (keep (comp :unconfirmed second)) completed)
          unknown (if session (pool/detach! session unsettled) unsettled)]
      (when @interrupted (.interrupt (Thread/currentThread)))
      (if (seq unknown) {:status "unconfirmed" :request-ids unknown} {:status "closed"}))))
