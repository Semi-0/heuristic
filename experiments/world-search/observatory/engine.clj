(ns observatory.engine
  "Single-owner continuation pump. Pure verifier expectations never cross into the worker."
  (:require [clojure.set :as set]
            [observatory.agents :as agents]
            [observatory.allocated-team :as allocated-team]
            [observatory.allocation-remote :as remote]
            [observatory.allocation :as allocation]
            [observatory.allocation-runtime :as runtime]
            [observatory.controller :as controller]
            [observatory.isolate :as isolate]
            [observatory.scene :as scene]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]
            [propagators.compiler-2.session.host :as host]
            [propagators.helpers.task-queue :as queue]
            [propagators.runner :as runner]
            [search.adapter :as search]
            [search.flow :as flow]
            [search.live :as live]
            [world.primitives :as w]
            [world.situations :as sit])
  (:import [java.lang.management ManagementFactory]
           [java.util.concurrent LinkedBlockingQueue TimeUnit]))

(defn- allocated []
  (let [bean (ManagementFactory/getThreadMXBean)]
    (when (instance? com.sun.management.ThreadMXBean bean)
      (.getThreadAllocatedBytes ^com.sun.management.ThreadMXBean bean (.getId (Thread/currentThread))))))

(defn- counter [metrics]
  (fn [advance]
    (fn [state continuations]
      (when-not (queue/queue-empty? (:tasks state))
        (vswap! metrics update :activations inc))
      (advance state continuations))))

(defn- stop! [reason] (throw (ex-info (name reason) {:reason reason})))

(def ^:private role-limit 3)

(defn- start! [{:keys [invoke emit metrics elapsed notify allocator] :as ctx} id kind checkpoint data]
  (let [revision (inc (get-in @metrics [:revisions id] 0))
        meta {:id id :revision revision :kind kind :parent checkpoint}]
    (when (or (> revision role-limit) (>= (:calls @metrics) 24)
              (>= (:tokens @metrics) 160000) (> (elapsed) 600000))
      (stop! :budget))
    (vswap! metrics #(-> % (update :calls inc) (assoc-in [:revisions id] revision)))
    (emit :dispatch meta)
    (let [payload (merge data meta)
          deadline (min 600000 (+ (elapsed) 121000))]
      [meta (cond allocator payload
                  (remote/remote? invoke) (allocated-team/initial-call! ctx payload deadline)
                  :else (agents/submit invoke payload notify))
       deadline])))

(defn- response! [{:keys [emit metrics elapsed finished-at]} [meta pending]]
  (let [reply (if (map? pending) pending (deref pending 121000 {:error :timeout}))]
    (when-let [error (:error reply)]
      (when (future? pending) (future-cancel pending))
      (throw (ex-info "No implementation received" {:reason error :request-error true})))
    (vswap! metrics update :tokens + (or (:tokens reply) 0))
    (when (or (> (:tokens @metrics) 160000) (> (elapsed) 600000)) (stop! :budget))
    (emit :reply (cond-> (merge meta reply)
                   finished-at (assoc :queue-ms (quot (- (System/nanoTime) finished-at) 1000000))))
    (:source reply)))

(defn- dependencies [jobs job]
  (loop [todo (:needs job) known #{}]
    (if-let [id (first todo)]
      (recur (concat (rest todo) (remove known (:needs (jobs id)))) (conj known id))
      known)))

(defn- bind-checks [task waves]
  ;; A public verifier sees only its named ports and their prerequisites.
  ;; Every source visible to that verifier must also enter its TTMS support.
  (let [ordered (mapcat identity waves)
        jobs (into {} (map (juxt :id identity)) ordered)
        exports (into {} (for [{:keys [id owns]} ordered port owns] [port id]))
        ids (concat ["accepted" "architect"] (keys jobs)
                    (map :id (mapcat :alternatives ordered)) (map :id (:relations task)))]
    (when-not (apply distinct? ids) (stop! :conflicting-check-name))
    (mapv (fn [{:keys [ports cases] :as check}]
            (when-not (and (seq ports) (every? exports ports) (seq cases))
              (stop! :invalid-check))
            (let [required (dependencies jobs {:needs (mapv exports ports)})]
              (assoc check :needs (filterv required (map :id ordered)))))
          (:relations task))))

(defn- plan! [{:keys [worker task emit layout mode legacy? team allocation] :as ctx}]
  (loop [prompt (str (tasks/architect task) (when allocation allocated-team/instructions))]
    (let [call (start! ctx "architect" :decompose "root" {:prompt prompt})
          source (response! ctx call)
          result (if allocation (allocated-team/plan! ctx source) (isolate/query! worker {:plan source}))
          waves (try ((if legacy? tasks/jobs tasks/teams) task (:plan result)) (catch Exception _ nil))
          parallel? (and (= :live mode) (> (count (:ports task)) 1))]
      (if (and waves (or (not parallel?) (some #(> (count (mapcat tasks/authors %)) 1) waves)))
        (let [checks (when (seq (:relations task)) (bind-checks task waves))
              program (cond checks (controller/contract-source waves checks (:schema ctx))
                            legacy? (controller/source waves)
                            :else (controller/open-source waves))]
          (emit :plan (cond-> {:id "accepted" :source source :controller program :waves waves :layout layout}
                        checks (assoc :obligations (mapv #(select-keys % [:id :needs]) checks))
                        (not legacy?) (assoc :policy (str (:source @team)
                                                          (when allocation
                                                            (str "\n" (get-in allocation [:prepared :author])))))))
          [waves program checks (:callback result)])
        (let [reason (or (:error result) "Invalid job graph, port ownership or parallel decomposition.")]
          (emit :rejected (assoc (first call) :reason reason))
          (if (< (:revision (first call)) role-limit)
            (recur (str (tasks/architect task) (when allocation allocated-team/instructions)
                        "\nCorrect this plan:\n" source "\n" reason))
            (stop! :invalid-plan)))))))

(defn- check! [{:keys [worker trace? metrics]} sources cases]
  (let [request {:sources sources :expressions (mapv first cases) :trace? trace?}
        {:keys [error values scene exports trace-ms]} (isolate/query! worker request)]
    (vswap! metrics update :capture-ms + (or trace-ms 0))
    (if error {:invalid error}
      (let [checks (mapv (fn [[expr expected] got]
                           {:expression expr :expected expected :actual got :pass (= got expected)})
                         cases values)
            failed (first (remove :pass checks))]
        {:scene scene :exports exports :checks checks :pass (and (= (count checks) (count cases)) (nil? failed))
         :reason (when failed (str (:expression failed) " returned " (:actual failed)
                                   ", expected " (:expected failed)))}))))

(defn- support [mapping o]
  (vec (sort-by :id (for [{:keys [source timestamp premises-status]} (:evidence o)]
                      {:id (get mapping source "context") :version timestamp :status premises-status}))))

(defn- launch [{:keys [task jobs authors order emit metrics elapsed] :as ctx}
               {:keys [cursor prior accepted corrections unavailable]} req]
  (let [{:keys [target kind owner]} (get-in cursor [:machine :waiting (:ticket req) :state :request])
        id (:role owner)
        job (authors id)
        goal (jobs (:id target))
        needs (dependencies jobs job)
        deps (mapv accepted (filter needs order))
        parent (str (:checkpoint req))
        correction (get corrections id)
        facts (when (:alternatives goal)
                {:goal (:id goal) :prior prior :unavailable unavailable :calls-left (- 24 (:calls @metrics))
                 :revisions-left (- role-limit (get-in @metrics [:revisions id] 0))
                 :tokens-left (- 160000 (:tokens @metrics)) :ms-left (- 600000 (elapsed))})]
    (when-not (and job (some #{job} (tasks/authors goal)) (every? string? deps))
      (stop! :missing-dependency))
    (when (and (< (:schema ctx) 3) (= kind :repair) (nil? correction))
      (emit :backjump {:id id :from (get-in prior [id :world]) :world parent
                       :retained (filterv #(contains? accepted %) order)}))
    {:target target :req req :job job :deps deps :contest? (boolean facts)
     :call (start! ctx id (if correction :correct kind) parent
                   {:job job :prompt (str (tasks/prompt task job deps (or correction (prior id)))
                                          (when facts (tasks/competition-context goal id facts)))})}))

(defn- cases [task ports] (vec (mapcat #(get-in task [:ports % :cases]) ports)))

(defn- transition!
  "Observe the receipt's child before its next continuation can backjump.
   Keep only that tip and the projected events, never the intermediate machines."
  [metrics f]
  (let [tip (volatile! nil)
        steps (volatile! [])
        collect (fn [_ fields] (vswap! steps conj fields))]
    (binding [search/*event*
              (fn [kind machine]
                (when (= kind :schedule)
                  (when-not @tip (vreset! tip (get-in machine [:ready 0 :state :situation])))
                  (controller/measure! metrics machine)
                  (controller/emit-step! collect machine)))]
      [(f) @tip @steps])))

(defn- resume! [{:keys [owner metrics]} cursor receipt]
  (if owner
    (transition! metrics #(live/submit! owner 'team:search receipt))
    (let [next (-> (search/resume cursor receipt) (assoc-in [:machine :tokens] (:tokens @metrics)))]
      [next (-> next :machine :ready peek :state :situation) []])))

(defn- consume-source [{:keys [task emit owner] :as ctx} state
                       {:keys [req job deps target call contest?] :as item} source]
  (let [{:keys [id owns]} job
        goal (:id target)
        _ (when (and (:contracts ctx)
                     (not= deps (mapv (:accepted state) (filter (dependencies (:jobs ctx) job) (:order ctx)))))
            (stop! :stale-dependency))
        ;; A rejected implementation is scoped to the immutable dependency
        ;; sources and contract. Each use still needs its own TTMS receipt.
        key [goal deps source]
        cached (when (or contest? (:contracts ctx)) (get-in state [:local-checks key]))
        {:keys [pass exports invalid] :as result} (or cached (check! ctx (conj deps source) (cases task owns)))
        invalid (or invalid
                    (when (not= (count (:checks result)) (count (cases task owns)))
                      "Incomplete compiler response.")
                    (when (not= (set owns) (set/intersection (set exports) (set (keys (:ports task)))))
                      "Candidate must define all and only its owned public ports."))
        meta (first call)]
    (if invalid
      (let [prior {:reason invalid :source source}]
        (emit :rejected (assoc meta :reason invalid))
        ;; Protocol or compilation errors never publish a logical premise.
        (if owner
          (assoc-in state [:corrections id] prior)
          (let [next-call (start! ctx id :correct (:parent meta)
                                  {:job job :prompt (tasks/prompt task job deps prior)})]
            (recur ctx state (assoc item :call next-call) (response! ctx next-call)))))
      (let [version (when (and pass (:contracts ctx))
                      (get (:versions state) [goal source] (inc (count (:versions state)))))
            receipt (if (:contracts ctx) (or version 0) pass)
            [cursor tip steps] (resume! ctx (:cursor state) (assoc req :value receipt))
            obs (w/observe (:world tip) (:cell target))
            mapping (assoc (:mapping state) (:port target) id)
            checked (cond-> (merge meta (dissoc result :exports)
                                   {:world (str (sit/id tip)) :support (support mapping obs)})
                      version (assoc :artifact version))]
        (when-not (and (= :ready (:status obs)) (= pass (:value obs)) (sit/current? tip obs))
          (stop! :unverified-receipt))
        (emit :resume meta)
        (emit :checked checked)
        (doseq [step steps] (emit :step step))
        (when (and (>= (:schema ctx) 3) (not pass))
          ;; Observe the actual recovered ticket even when another branch
          ;; wins before the scheduler has a reason to spend a repair call.
          (when-let [retry (some (fn [{:keys [request state]}]
                                   (let [action (:request state)]
                                     (when (and (= :repair (:kind action)) (= id (get-in action [:owner :role])))
                                       request))) (vals (get-in cursor [:machine :waiting])))]
            (emit :backjump {:id id :from (:world checked) :world (str (:checkpoint retry))
                             :retained (filterv #(contains? (:accepted state) %) (:order ctx))})))
        (when (and contest? pass)
          (emit :promote {:id goal :winner id :revision (:revision meta) :world (:world checked)
                          :superseded (filterv #(not= id %) (mapv :id (get-in ctx [:jobs goal :alternatives])))
                          :support (:support checked) :pass true}))
        (cond-> (-> state (assoc :cursor cursor :mapping mapping) (update :corrections dissoc id))
          pass (assoc-in [:accepted goal] source)
          version (assoc-in [:versions [goal source]] version)
          version (update :saved dissoc goal)
          version (assoc-in [:owners goal] {:id id :revision (:revision meta) :source source :turn (first (:lease item))
                                             :artifact version :port (:port target)})
          (and (or (:contracts ctx) (and contest? (not pass))) (not cached))
          (assoc-in [:local-checks key] (assoc result :reused (select-keys meta [:id :revision])))
          (not pass) (assoc-in [:prior id] (assoc checked :source source)))))))

(defn- consume [{:keys [emit] :as ctx} state {:keys [call contest?] :as item}]
  (let [reply (if (:transport-loss item)
                {:reason :provider-unconfirmed}
                (try (response! ctx call)
                     (catch clojure.lang.ExceptionInfo e
                       (if (and contest? (:request-error (ex-data e)))
                         (select-keys (ex-data e) [:reason])
                         (throw e)))))]
    (if (string? reply)
      (consume-source ctx state item reply)
      ;; An unavailable author supplied no logical observation. The search
      ;; can still have other outstanding tickets for this very port.
      (let [meta (first call)]
        (emit :unavailable (cond-> (assoc meta :reason (name (:reason reply)))
                             (:transport-loss item) (assoc :transport-loss true :request (:lease item))))
        (update state :unavailable (fnil conj #{}) (:id meta))))))

(defn- integrate! [{:keys [task order emit metrics trace?] :as ctx} {:keys [cursor accepted mapping]}]
  (let [tip (get-in cursor [:machine :answers 0 :situation])
        root (w/observe (:world tip) "accepted")
        sources (mapv accepted order)
        tests (into (cases task (keys (:ports task)))
                    (concat (mapcat :cases (:relations task)) (:held task)))
        result (check! ctx sources tests)
        start (System/nanoTime)
        graph (when trace? (try (scene/capture (:world tip) "accepted") (catch Exception _ nil)))]
    (vswap! metrics update :capture-ms + (quot (- (System/nanoTime) start) 1000000))
    (emit :join {:id "accepted" :world (str (sit/id tip))
                 :needs (into order (map :id (:relations task))) :scene graph
                 :support (support mapping root) :checks (:checks result) :pass (:pass result)})
    (when-not (and (true? (:value root)) (sit/current? tip root) (:pass result))
      (stop! :integration-failed))
    {:held (mapv :actual (take-last (count (:held task)) (:checks result)))
     :checks (count tests) :steps (get-in cursor [:machine :steps])}))

(defn- replay-stages! [{:keys [library emit metrics order] :as ctx} code]
    (loop [state {:cursor (search/open-flow library code) :accepted {} :prior {} :mapping {}}]
      (let [cursor (controller/drain (:cursor state) emit metrics)
            state (assoc state :cursor cursor)]
        (case (get-in cursor [:machine :status])
          :completed (integrate! ctx state)
          :suspended
          (let [batch (atom [])
                requests (sort-by #(.indexOf order (get-in cursor [:machine :waiting (:ticket %) :state :request :target :id]))
                                  (search/requests cursor))
                next-state
                (try
                  (doseq [r requests] (swap! batch conj (launch ctx state r)))
                  (vswap! metrics update :peak-requests max (count @batch))
                  (reduce (partial consume ctx) state @batch)
                  (finally (doseq [{[_ f] :call} @batch] (future-cancel f))))]
            (recur next-state))
          (stop! (or (get-in cursor [:machine :failures 0 :status]) :search-failed))))))

(defn- notifications [{:keys [recorded queue expected allocator]} pending]
  ;; Snapshot arrived workers in FIFO order. Drop notifications from closed
  ;; tickets without confusing them with the next revision of the same role.
  (if recorded
    (let [queued (first @recorded)
          prefix (filterv pending @expected)]
      (when-not (and (vector? queued) (every? pending queued)
                     (= prefix (vec (take (count prefix) queued)))
                     (= queued (vec (distinct queued))))
        (stop! :invalid-notifications))
      (vreset! expected queued)
      (vswap! recorded rest)
      queued)
    (if allocator (allocated-team/queued allocator pending)
      (vec (for [[[id revision]] (.toArray ^LinkedBlockingQueue queue)
                 :when (= revision (get-in pending [id :call 0 :revision]))] id)))))

(defn- admission [{:keys [authors roles order team capacity emit metrics schema goals] :as ctx}
                  {:keys [cursor accepted corrections unavailable] :as state} pending]
  (let [waiting (get-in cursor [:machine :waiting])
        request #(get-in waiting [(:ticket %) :state :request])
        tickets (into {} (for [r (search/requests cursor)] [(get-in (request r) [:owner :role]) r]))
        active (set (keys pending))
        offers (vec (for [id roles :when (and (tickets id) (not (active id)))
                          :let [{:keys [needs priority]} (authors id)]]
                      {:role id :goal (goals id) :attempts (get-in @metrics [:revisions id] 0)
                       :needs (zipmap needs (repeat true)) :priority (or priority {})
                       :kind (if (get corrections id) "correct" (name (:kind (request (tickets id)))))}))
        queued (if (>= schema 3) (notifications ctx pending) [])
        board {:active (filterv active roles) :done (zipmap (keys accepted) (repeat true))
               :goals goals :queued queued :unavailable (filterv (or unavailable #{}) roles)
               :role-limit role-limit :calls-left (- 24 (:calls @metrics))
               :capacity capacity :offers offers}
        {:keys [admitted] :as decision}
        (cond-> (assoc ((:select @team) board) :active (:active board)
                       :done (filterv #(contains? accepted %) order))
          (>= schema 3) (assoc :queued queued))]
    ;; A strategy only has access to existing tickets, available slots and
    ;; sources whose dependencies were actually checked by this supervisor.
    (when-not (and (vector? admitted)
                   (= (count admitted) (count (set admitted)))
                   (<= (+ (count admitted) (count active)) capacity)
                   (every? (set (map :role offers)) admitted))
      (stop! :invalid-admission))
    (if (:allocator ctx)
      (allocated-team/schedule! ctx state pending offers decision #(launch ctx state (tickets %)))
      (do (emit :admit decision)
          (when (and (empty? active) (empty? admitted))
            (stop! (if (or (seq (:exhausted decision)) (zero? (:calls-left board))) :budget :no-progress)))
          (mapv tickets admitted)))))

(defn- retire! [{:keys [emit roles]} pending state]
  ;; Only the Lain continuation decides that a ticket is dead. A completed
  ;; future can already be in the queue, so cancellation alone is insufficient.
  (let [waiting (flow/outstanding (get-in state [:cursor :machine]))]
    (doseq [id roles :let [{:keys [req call target]} (get @pending id)]
            :when (and req (not (contains? waiting (:ticket req))))]
      (let [[meta f] call]
        (vswap! pending dissoc id)
        (future-cancel f)
        (emit :retire (cond-> (assoc meta :goal (:id target))
                        (not (contains? (:accepted state) (:id target)))
                        (assoc :cause "withdrawn")))))))

(defn- next-result! [{:keys [elapsed expected]} pending ^LinkedBlockingQueue queue tape]
  (when (empty? pending) (stop! :no-progress))
  (let [oldest (apply min-key #(nth (:call %) 2) (vals pending))
        deadline (nth (:call oldest) 2)
        [key finished] (if tape
                         [(first @tape) nil]
                         (loop []
                           (when-let [[[role rev] :as notice]
                                      (.poll queue (max 0 (- deadline (elapsed))) TimeUnit/MILLISECONDS)]
                             (if (= rev (get-in pending [role :call 0 :revision]))
                               notice (recur)))))
        [id revision] key
        item (get pending id)]
    (if (and (not tape) (nil? key))
      (do (future-cancel (second (:call oldest)))
          [(assoc-in oldest [:call 1] (deliver (promise) {:error :timeout})) nil])
      (do
        (when-not (and item (= revision (get-in item [:call 0 :revision])))
          (stop! :unexpected-reply))
        (when tape
          (when (and (seq @expected) (not= (first @expected) id)) (stop! :unexpected-reply))
          (vswap! expected rest)
          (vswap! tape rest))
        [item finished]))))

(defn- participants [ctx owners goals]
  ;; Only the requests that supplied these exact source versions belong
  ;; to this observation. A saved implementation keeps its original lease.
  (when (= 3 (get-in ctx [:allocation :version]))
    {:authors (mapv #(:id (owners %)) goals)
     :turns (mapv #(:turn (owners %)) goals)}))

(defn- mirror-recovery
  "Project a Lain backjump onto the external source store. Verify the
   declared versions and surviving receipts before exposing any sources."
  [{:keys [contracts emit order jobs] :as ctx} {:keys [owners accepted] :as state}
   {:keys [situation recovery]}]
  (let [{:keys [attempt check pivot involved versions invalidated retained]} recovery]
    (if (or (nil? attempt) (= attempt (:attempt state))) state
      (let [reason (get-in state [:diagnostics [check involved versions]])
            facts (sit/assignments situation)
            authors (mapv :id (tasks/authors (jobs pivot)))
            producer (comp :id owners)
            previous (assoc (select-keys (owners pivot) [:source :revision]) :reason reason
                            :producer (producer pivot)
                            :peers (mapv accepted (remove #{pivot} involved)))]
        (when-not (and reason (= attempt (inc (:attempt state 0)))
                       (= involved (:needs (contracts check))) (some #{pivot} involved)
                       (= versions (mapv #(:artifact (owners %)) involved))
                       (= retained (filterv #(and (owners %) (not ((set invalidated) %))) order))
                       (= (or (:deferred recovery) []) (filterv #(not (owners %)) order))
                       (every? (fn [id]
                                 (let [{:keys [port artifact]} (owners id)]
                                   (if (some #{id} retained) (= artifact (facts port))
                                     (not (contains? facts port))))) (keys owners)))
          (stop! :invalid-recovery))
        (emit :reopen (merge (assoc recovery :id pivot :reason reason :world (str (sit/id situation)))
                             (participants ctx owners involved)))
        (-> state
            (assoc :attempt attempt :accepted (select-keys accepted retained)
                   :repair-context {:pivot pivot :reopened authors :displaced [(producer pivot)]
                                    :participants (mapv producer involved) :retained (mapv producer retained)}
                   :owners (select-keys owners retained))
            (update :saved merge (select-keys owners invalidated))
            (update :corrections #(apply dissoc % authors))
            (update :prior merge (zipmap authors (repeat previous))))))))

(defn- verify-request!
  "Evaluate a public interaction or a saved implementation in the isolated
   worker. Only complete observations can become logical receipts."
  [{:keys [jobs order contracts emit task] :as ctx} {:keys [accepted owners] :as state}
   req {:keys [kind role needs port test]}]
  (let [joint? (= kind :joint)
        contract (contracts role)
        job (jobs role)
        old (get-in state [:saved role])
        required (if joint? (:needs contract) (filterv (dependencies jobs job) order))
        sources (mapv accepted required)
        versions (mapv #(:artifact (owners %)) required)
        tests (if joint? (:cases contract) (cases task (:owns job)))
        key [role sources (:source old)]
        cached (when old (get-in state [:local-checks key]))]
    (when-not (and (= port (:cell req)) (seq tests) (every? string? sources)
                   (if joint? (= needs required) (and old (= port (:port old)))))
      (stop! :invalid-verification))
    (let [{:keys [pass checks reason] :as result}
          (or cached (check! ctx (cond-> sources (not joint?) (conj (:source old))) tests))]
      (when-not (and (boolean? pass) (= (count checks) (count tests)))
        (stop! :incomplete-verification))
      (let [value (if joint? pass (if pass (:artifact old) 0))
            [cursor tip steps] (resume! ctx (:cursor state) (assoc req :value value))
            mapping (assoc (:mapping state) port (if joint? role (:id old)))
            obs (w/observe (:world tip) test)
            expected (if joint? (conj (set (map #(:port (owners %)) required)) port) #{port})]
        (when-not (and (= :ready (:status obs)) (= pass (:value obs)) (sit/current? tip obs)
                       (= expected (set (map :source (:evidence obs)))))
          (stop! :unverified-receipt))
        (emit kind (cond-> (assoc (dissoc result :exports) :id role :needs required :versions versions
                                  :support (support mapping obs) :world (str (sit/id tip)))
                     joint? (merge (participants ctx owners required))
                     old (assoc :winner (:id old) :revision (:revision old) :artifact (:artifact old))))
        (doseq [step steps] (emit :step step))
        (cond-> (assoc state :cursor cursor :mapping mapping)
          (and old (not cached))
          (assoc-in [:local-checks key] (assoc result :reused (select-keys old [:id :revision])))
          (and joint? (not pass))
          (assoc-in [:diagnostics [role required versions]] (str role " " reason))
          (and old pass) (assoc-in [:accepted role] (:source old))
          (and old pass) (assoc-in [:owners role] old)
          (and old pass) (update :saved dissoc role)
          (and old (not pass))
          (update :prior merge (zipmap (map :id (tasks/authors job))
                                       (repeat {:reason reason :source (:source old)}))))))))

(defn- observe-session [metrics f]
  ;; A view may disappear independently of the running search. Keep
  ;; observer failures out of both verifier evidence and replay decisions.
  (try (f)
       (catch InterruptedException e (throw e))
       (catch Exception _
         (vswap! metrics update :observer-errors (fnil inc 0))
         nil)))

(defn- dispatch! [{:keys [allocator metrics queue] :as ctx} state pending tape]
  (let [tickets (admission ctx state @pending)
        [item finished]
        (if allocator
          (allocated-team/receive! ctx pending tape)
          (do
            (doseq [req tickets]
              (let [item (launch ctx state req)]
                (vswap! pending assoc (get-in item [:job :id]) item)))
            (vswap! metrics update :peak-requests max (count @pending))
            (let [[item :as result] (next-result! ctx @pending queue tape)]
              (vswap! pending dissoc (get-in item [:job :id]))
              result)))]
    (if item (consume (assoc ctx :finished-at finished) state item) state)))

(defn- connected! [{:keys [emit metrics playback attach-session!] :as ctx} code]
  (let [queue (LinkedBlockingQueue.)
        tape (when playback (volatile! (:order playback)))
        pending (volatile! {})
        release (volatile! nil)
        source (w/source (live/install (controller/compiler)) "graph.lain" code)
        [owner _ steps] (transition! metrics #(live/open! source))
        allocator (volatile! nil)
        ctx (assoc ctx :owner owner :queue queue :expected (volatile! [])
                       :recorded (when tape (volatile! (:notifications playback)))
                       :notify (when-not tape (fn [key t] (.add queue [key t]))))]
    (try
      (when (:allocation ctx) (vreset! allocator (allocated-team/open! ctx pending)))
      (when attach-session!
        (vreset! release (observe-session metrics #(attach-session! owner))))
      (doseq [step steps] (emit :step step))
      (let [ctx (assoc ctx :allocator @allocator)]
       (loop [state {:cursor (live/state owner 'team:search) :accepted {} :prior {} :mapping {}}]
        (when-not @allocator (retire! ctx pending state))
        (let [machine (get-in state [:cursor :machine])]
          (case (:status machine)
            :completed
            (do (when (and tape (or (seq @tape) (and (>= (:schema ctx) 3) (seq @(:recorded ctx)))))
                  (stop! :unused-reply))
                (cond-> (integrate! ctx state)
                  @allocator (merge (allocated-team/verify! ctx pending tape))))
            :suspended
            (let [req (first (search/requests (:cursor state)))
                  task (get-in machine [:waiting (:ticket req)])
                  ;; A continuing author can predate the latest backjump.
                  ;; The receiving continuation owns the current evidence.
                  parent (some :parent (rseq (:frames task)))
                  state (mirror-recovery ctx state (or parent (:state task)))
                  q (get-in task [:state :request])]
              (if (#{:joint :recheck} (:kind q))
                (recur (verify-request! ctx state req q))
                (recur (dispatch! ctx state pending tape))))
            (stop! (or (get-in machine [:failures 0 :status]) :search-failed))))))
      (finally
        (try
          (if @allocator
            (let [closed (runtime/close! @allocator)]
              (vswap! metrics assoc :awaiting-release (count (:request-ids closed))))
            (doseq [{[_ f] :call} (vals @pending)] (future-cancel f)))
          (finally
            (try (when-let [detach @release] (observe-session metrics detach))
                 (finally (host/close! owner)))))))))

(defn- drive! [ctx]
  (let [[waves code checks callback] (plan! ctx)
        jobs (mapcat identity waves)
        authors (mapcat tasks/authors jobs)
        ctx (assoc ctx :callback callback :jobs (into {} (map (juxt :id identity) jobs)) :order (mapv :id jobs)
                       :contracts (when checks (into {} (map (juxt :id identity) checks)))
                       :goals (into {} (for [job jobs author (tasks/authors job)] [(:id author) (:id job)]))
                       :authors (into {} (map (juxt :id identity) authors)) :roles (mapv :id authors))]
    (if (:legacy? ctx) (replay-stages! ctx code) (connected! ctx code))))

(defn execute
  "An optional trusted :attach-session! receives the existing compiler host
   after opening and may return an unsubscribe function. The driver owns
   advancement and closure. The callback never enters a worker or journal.
   :allocation {} enables the architect's allocation callback for local
   transports or shared provider completions. A :journal inside that map
   receives the separate redacted lease replay."
  [{:keys [task mode sink invoke trace?] :or {mode :team task tasks/expression trace? true} :as options}]
  (let [{:keys [emit events elapsed] :as journal} (trace/journal sink (:layout options))
        before (allocated)
        metrics (volatile! {:calls 0 :tokens 0 :peak-checkpoints 0 :peak-futures 0
                            :capture-ms 0 :activations 0 :peak-requests 0})
        playback (::agents/playback (meta invoke))
        schema (if playback (:schema playback) (if (seq (:relations task)) 4 3))
        legacy? (= 1 schema)
        requested (if playback (when (:allocated playback) (or (:allocation options) {}))
                    (:allocation options))
        allocation (when requested
                     (when (or (and (= mode :live) (not (remote/remote? invoke))) (< schema 3))
                       (throw (ex-info "Live allocation requires a managed provider transport" {})))
                     (let [version (:allocation-version playback 3)]
                       (assoc requested :version version
                              :prepared (allocation/for-version
                                          (or (:prepared requested) (allocation/prepare (:library options))) version))))
        capacity (or (:capacity playback) (:capacity options) 3)
        ctx (merge options journal {:metrics metrics :task task :trace? trace?
                                   :schema schema :team (if (>= schema 3) (:dispatch options) (:team options))
                                   :legacy? legacy? :playback playback :capacity capacity :allocation allocation
                                   :invoke (or invoke (agents/scripted task mode))})]
    (when (and (remote/remote? invoke) (not (and allocation (:pool invoke))))
      (throw (ex-info "Remote teams require allocation and a shared pool" {})))
    (when-not (and (integer? capacity) (<= 1 capacity 12))
      (throw (ex-info "Expected 1 to 12 concurrent requests" {})))
    (when-not (#{1 2 3 4} schema) (throw (ex-info "Unknown replay schema" {})))
    (emit :start (cond-> {:schema schema :title (:title task) :mode mode :problem (:problem task)}
                   allocation (assoc :allocated true)
                   (#{2 3} (:version allocation)) (assoc :allocation-version (:version allocation))
                   (not legacy?) (assoc :capacity capacity)
                   (= mode :live) (assoc :model (or (System/getenv "GUIDE_MODEL") "qwen3.8-flash-next"))))
    (let [result (try
                   (binding [runner/*advance-transform* (counter metrics)] (drive! ctx))
                   (catch Exception e
                     (if-let [reason (:reason (ex-data e))]
                       {:reason reason}
                       (do (emit :stopped {:reason :runtime-error}) (throw e)))))
          stats (merge (dissoc @metrics :revisions) result
                       {:ms (elapsed) :allocated-bytes (when before (- (allocated) before))
                        :repairs (count (filter #(and (= :dispatch (:type %)) (= :repair (:kind %))) @events))
                        :backjumps (count (filter #(#{:backjump :reopen} (:type %)) @events))})
          status (if (:reason result) :stopped :accepted)]
      (emit status {:id "accepted" :metrics stats :reason (:reason result)})
      {:status status :events @events :metrics stats})))
