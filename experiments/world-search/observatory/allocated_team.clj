(ns observatory.allocated-team
  "Connect agent transports to the existing OpenSession ticket pump.
   The architect supplies both the goal network and its allocation callback."
  (:require [observatory.agents :as agents]
            [observatory.allocation :as allocation]
            [observatory.allocation-remote :as remote]
            [observatory.allocation-runtime :as runtime]
            [observatory.isolate :as isolate]
            [search.flow :as flow]))

(def instructions
  (str "\nAlso define wake-on and on-wake to control worker allocation. Example\n"
       "(define wake-on (data:vector))\n"
       "(define on-wake (allocation:watch (network [b]\n"
       "  (allocation:workers b (data:get (data:get b :roster) :ready) 30000))))\n"
       "The roster lists :ready, :running, :repair, :done, :withdrawn, :unavailable and :unconfirmed. "
       "Unavailable authors supplied no proof. Unconfirmed calls still occupy slots. "
       "Roster :authors and :goals correspond by index. For a reopened joint check, :displaced lists the "
       "previous producer, :reopened its candidate roles, :participants the actual authors involved, "
       "and :retained the surviving authors. (allocation:one-per-goal b order) avoids duplicate work. "
       "Board b includes :remaining, :capacity, :busy, :draining, :waiting and :backjumps. "
       "When using a shared provider, :capacity already accounts for other solves. "
       "allocation:workers keeps running roles and grants turns in the order you supply. "
       "Use (allocation:offer team credits wake-ms) to retain only team members. "
       "Use (data:put offer :feedback-first true) to consume queued replies before the next allocation. "
       "Optional :coverage lists one representative author per roster entry. After a reply, "
       "the next callback may wait if all ready groups have running members, until another receipt or wake. "
       "Return (allocation:resample offer) from on-wake to reuse this callback with new evidence. "
       "On a joint repair (allocation:track board role) captures a claim for that exact next turn. "
       "(allocation:verdict claim board) returns :none until a matching outcome, then a row with "
       ":event, :pass, :check, :goals, :authors, :turns and :versions. Cite the event number in :basis. "
       "Use :learned for a vector of passed claims with :goal, :role, :turn, :outcome and the :rule source Situation. "
       "Credits are an ordered vector of their names. You can leave slots idle."))

(defn plan! [{:keys [allocation worker metrics capacity]} source]
  (let [prelude (:author (:prepared allocation))
        initial {:capacity capacity :remaining (- 24 (:calls @metrics))}]
    (if (> (+ (count prelude) 1 (count source)) 32768)
      {:error "Combined plan exceeds the source limit."}
      (let [answer (isolate/query! worker {:plan (str prelude "\n" source) :observations initial})]
        (cond
          (:error answer) answer
          (:continuation answer) (assoc answer :callback {:source source :prior nil :origin [initial]})
          :else {:error "The team needs an on-wake allocation network."})))))

(defn- stop! [reason] (throw (ex-info (name reason) {:reason reason})))

(defn completions
  "Use the same explicit provider pool for planning and implementation.
   The caller must reuse the pool across solves on this provider."
  [options]
  (when-not (:pool options) (throw (ex-info "Missing shared provider pool" {})))
  (remote/completions options (comp agents/code-messages :payload)))

(defn- transport [invoke]
  (if (remote/remote? invoke)
    ;; Preserve transport failures until the ledger has accounted for
    ;; their physical slot. Only terminal replies enter code validation.
    (update invoke :invoke
            (fn [send!]
              (fn [issue id]
                (let [start (System/nanoTime)
                      raw (send! issue id)]
                  (assoc (agents/validated start (agents/code-reply raw))
                         ::finished (System/nanoTime))))))
    (fn [{:keys [payload]}]
      (assoc (agents/call! invoke payload) ::finished (System/nanoTime)))))

(defn initial-call!
  "Acquire one turn for the first author. Supply changes can wake the
   owner while waiting, but an issued request is never resubmitted."
  [{:keys [allocation invoke elapsed]} payload deadline]
  (let [prepared (:prepared allocation)
        roles [(:id payload)]
        rt (runtime/open! prepared {:roles roles :remaining 1 :capacity 1
                                    :prepare-issue (constantly payload)}
                          (transport invoke) nil)
        order ((:bootstrap prepared) {:ready roles :timeout (max 0 (- deadline (elapsed)))})]
    (try
      (loop [issued? false]
        (when (>= (elapsed) deadline) (stop! :budget))
        (let [result (when-not issued?
                       (let [sample (runtime/sample rt nil {})]
                         (runtime/submit! rt sample {:version (:version sample) :plan order})))
              issued? (or issued? (seq (:issued result)))]
          (if (= "stale" (:status result))
            (recur false)
            (let [receipt (runtime/receive! rt (max 0 (- deadline (elapsed))))]
              (case (:status receipt)
                "wake" (recur issued?)
                "accepted" (dissoc (:value receipt) ::finished)
                "unconfirmed" (stop! :provider-unconfirmed)
                (stop! :budget))))))
      (finally (runtime/close! rt)))))

(defn open! [{:keys [allocation callback metrics roles capacity owner invoke playback]} pending]
  (let [ticket! (volatile! nil)
        prepare! (fn [{:keys [role request]}]
                   (when (contains? @pending role) (stop! :duplicate-worker))
                   (let [item (@ticket! role)]
                     (vswap! pending assoc role (assoc item :lease request))
                     (vswap! metrics update :peak-requests max (count @pending))
                     (get-in item [:call 1])))
        supply (when playback (volatile! (:supply playback)))
        rt (runtime/open! (:prepared allocation)
                          {:roles roles :capacity capacity :remaining (- 24 (:calls @metrics))
                           :objective {:owner owner :run 'team:search :target "accepted"}
                           :callback callback :prepare-issue prepare!}
                          (transport invoke) (:journal allocation))]
    (cond-> (assoc rt :ticket! ticket!)
      playback (assoc :arrivals (volatile! (:arrivals playback)) :supply supply
                      :replay-provider #(first @supply)))))

(defn queued [{:keys [completed]} pending]
  (vec (for [[[version role]] (.toArray ^java.util.concurrent.LinkedBlockingQueue completed)
             :when (= [version role] (get-in pending [role :lease]))] role)))

(defn- outcomes [events]
  ;; A failed interaction becomes visible at the validated backjump, even
  ;; if DDB reused a nogood and never invoked the public verifier again.
  (->> (rseq events)
       (keep (fn [{:keys [type seq pass id check needs involved] :as event}]
               (when (or (= type :reopen) (and (= type :joint) pass))
                 (assoc (select-keys event [:versions :authors :turns])
                        :check (or check id) :event seq :goals (or involved needs)
                        :pass (true? pass)))))
       (take 32) reverse vec))

(defn supported-claims? [history claims]
  (let [by-event (into {} (map (juxt :event identity)) history)]
    (and (vector? claims) (<= 1 (count claims) 12)
         (= (count claims) (count (distinct (map (juxt :basis :goal) claims))))
         (every? (fn [{:keys [basis goal role turn]}]
                   (let [{:keys [pass goals authors turns]} (by-event basis)]
                     (and pass (integer? basis) (integer? turn)
                          (some #{[goal role turn]} (map vector goals authors turns)))))
                 claims))))

(defn- source-actions [actions]
  (mapv #(update % :op name) actions))

(defn- schedule-once!
  [{:keys [allocator worker emit events metrics elapsed roles goals allocation]} withdrawn offers decision launch!]
  (let [{:keys [active done queued]} decision
        {:keys [draining remaining ready]} @(:board allocator)
        leaving (into (set withdrawn) (map second draining))
        current? (#{2 3} (:version allocation))
        feedback? (= 3 (:version allocation))
        roster (merge {:running (filterv (complement leaving) active) :ready ready :done done
                       :withdrawn withdrawn :unavailable (:unavailable decision [])
                       :unconfirmed (:awaiting decision [])
                       :repair (vec (for [{:keys [role kind]} offers
                                          :when (and (#{"repair" "correct"} kind) ((set ready) role))]
                                      role))}
                      (when current? {:authors roles :goals (mapv goals roles)
                                      :reopened [] :displaced [] :participants [] :retained []})
                      (dissoc (:repair-context decision) :pivot))
        history (when feedback? (outcomes @events))
        facts (cond-> {:roster roster :waiting (count queued) :progress (count done) :uncertain (count ready)
                       :backjumps (count (filter #(#{:backjump :reopen} (:type %)) @events))}
                feedback? (assoc :turn (inc (:version @(:board allocator))) :outcomes history
                                 :failure (or (when (:repair-context decision)
                                                (:event (last (remove :pass history)))) 0)))
        sample (runtime/sample allocator nil facts)
        start (elapsed)
        reply (allocation/proposal! (:prepared allocator) #(isolate/query! worker %) sample)
        duration (- (elapsed) start)
        admit (fn [{:keys [start idle credits board]}]
                (when-not (and (every? (set ready) start) (<= (count start) remaining))
                  (stop! :invalid-admission))
                (emit :admit (cond-> (assoc decision :admitted start :idle idle :credits credits
                                            :team (get-in reply [:plan :team]) :remaining (:remaining board)
                                            :withdrawn withdrawn :wake-ms (get-in reply [:plan :wake-ms]))
                               current? (assoc :callback-ms duration :phases-ns (:phases-ns reply)
                                               :cached-callback (:reused reply))
                               (:resample reply) (assoc :resample true)
                               feedback? (assoc :turn (:version board))
                               (and feedback? (:basis reply)) (assoc :basis (:basis reply))
                               (:learned reply) (assoc :learned (mapv #(update % :strategy source-actions)
                                                                      (:learned reply)))
                               (get-in reply [:plan :coverage]) (assoc :coverage (get-in reply [:plan :coverage]))
                               (and current? (:trials reply)) (assoc :trials (:trials reply))
                               (and current? (:retained reply))
                               (assoc :strategy (source-actions (:retained reply)))
                               (:provider board) (assoc :provider (:provider board)
                                                        :slots (+ idle (count start))))))]
    (vswap! metrics update :allocation-ms (fnil + 0) duration)
    (when-not (and (:continuation reply) (:plan reply)
                   (or (not (contains? reply :learned))
                       (and feedback? (supported-claims? history (:learned reply))))
                   (or (not feedback?) (not (contains? reply :basis))
                       (and (integer? (:basis reply)) (some #(= (:event %) (:basis reply)) history)))
                   (or (not current?) (not (contains? reply :trials))
                       (and (vector? (:trials reply)) (<= 1 (count (:trials reply)) 12)
                            (every? #(and (allocation/names? %) (every? (set roles) %)) (:trials reply)))))
      (emit :rejected {:id "architect" :reason (or (:error reply) "Missing allocation continuation")})
      (stop! :invalid-allocation))
    (vreset! (:ticket! allocator) launch!)
    (let [result (runtime/submit! (assoc allocator :on-schedule admit) sample reply)]
      (case (:status result)
        "stale" :stale
        "scheduled"
        (do
          (when-let [supply (:supply allocator)] (vswap! supply rest))
          (when (and (empty? (get-in result [:board :busy])) (or (empty? ready) (zero? remaining)))
            (stop! (if (or (seq (:exhausted decision)) (zero? remaining)) :budget :no-progress))))
        (stop! :invalid-allocation)))))

(defn schedule! [{:keys [allocator elapsed] :as ctx} state pending offers decision launch!]
  (let [waiting (flow/outstanding (get-in state [:cursor :machine]))
        withdrawn (filterv #(not (contains? waiting (get-in pending [% :req :ticket]))) (:active decision))
        observed (runtime/observe! allocator (:ready decision) [] withdrawn (count (:queued decision)))
        recovery (:repair-context state)
        decision (cond-> (assoc decision :ready (:ready observed))
                   (and (#{2 3} (get-in ctx [:allocation :version]))
                        recovery (not (contains? (:accepted state) (:pivot recovery))))
                   (assoc :repair-context recovery)
                   (seq (:unavailable state))
                   (assoc :unavailable (filterv (:unavailable state) (:roles ctx)))
                   (seq (:unconfirmed observed))
                   (assoc :awaiting (mapv second (:unconfirmed observed))))]
    (cond
      (:stranded observed)
      (do ((:emit ctx) :admit (assoc decision :stranded true :admitted [] :provider (:provider observed)
                                     :slots (- (:capacity observed) (count (:busy observed)))
                                     :remaining (:remaining observed)))
          (stop! :provider-unconfirmed))
      (:consume observed)
      ((:emit ctx) :admit (cond-> (assoc decision :consume true :admitted [] :remaining (:remaining observed))
                            (:covered observed) (assoc :covered true
                                                       :coverage (get-in observed [:offer :coverage]))))
      :else
      ;; Contention can invalidate a supply sample. Do not advance the proof
      ;; observation, spend a turn or commit the displaced callback on retry.
      (loop []
        (when (> (elapsed) 600000) (stop! :budget))
        (when (= :stale (schedule-once! ctx withdrawn offers decision launch!))
          (recur))))))

(defn receive!
  [{:keys [allocator emit elapsed expected metrics]} pending tape]
  (let [{:keys [arrivals wake-at]} allocator
        recorded (when arrivals (first @arrivals))
        deadline (reduce min 600000 (map #(get-in % [:call 2]) (vals @pending)))
        limit (max 0 (- deadline (elapsed)))
        {:keys [request status value] :as result}
        (cond arrivals (when recorded (runtime/replay-arrival! allocator recorded))
              (or (nil? @wake-at) (> (- @wake-at (System/nanoTime)) (* 1000000 limit)))
              (runtime/receive! allocator limit)
              :else (runtime/receive! allocator))
        event (merge {:request request :outcome status} (select-keys result [:disposition]))
        id (second request)
        item (get @pending id)]
    (when (and arrivals (or (nil? recorded) (not= recorded event))) (stop! :unexpected-arrival))
    (when-not result (stop! :budget))
    (when arrivals (vswap! arrivals rest))
    (emit :arrival event)
    (case status
      "wake" (when (seq @expected) (stop! :unexpected-arrival))
      "confirmed" (do (vswap! metrics update :provider-releases (fnil inc 0)) nil)
      (do
        (when-not (and item (= request (:lease item))
                       (or (empty? @expected) (= id (first @expected))))
          (stop! :unexpected-arrival))
        (vswap! expected rest)
        (vswap! pending dissoc id)
        (when (= status "unconfirmed")
          (vswap! metrics update :provider-losses (fnil inc 0)))
        (case (or (:disposition result) status)
          "unavailable" [(assoc item :transport-loss true) nil]
          "retired" (do (emit :retire (cond-> (assoc (first (:call item)) :goal (get-in item [:target :id])
                                                     :cause "withdrawn")
                                        (= status "unconfirmed") (assoc :transport-loss true :request request)))
                        nil)
          "accepted"
          (do
            (when tape
              (when-not (= (first @tape) [id (get-in item [:call 0 :revision])])
                (stop! :unexpected-reply))
              (vswap! tape rest))
            [(assoc-in item [:call 1] (dissoc (or value {:error :transport-error}) ::finished))
             (::finished value)])
          (stop! :unexpected-arrival))))))

(defn verify! [{:keys [allocator] :as ctx} pending tape]
  (let [result (runtime/check-goal! allocator)]
    (when-not (= "verified" (:status result)) (stop! :unverified-receipt))
    (while (or (seq @pending) (runtime/reported? allocator)
               (= "confirmed" (some-> allocator :arrivals deref first :outcome)))
      (when (receive! ctx pending tape) (stop! :unexpected-arrival)))
    (when (some-> allocator :arrivals deref seq) (stop! :unused-reply))
    {:premises (:premise-count result) :remaining (get-in result [:board :remaining])}))
