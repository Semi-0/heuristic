(ns observatory.swe.bridge
  "Keep ticket ownership, TTMS verification and DDB inside the Lain cursor."
  (:require [clojure.java.io :as io]
            [clojure.data.json :as json]
            [lain-harness.completion :as completion]
            [observatory.controller :as controller]
            [observatory.isolate :as isolate]
            [observatory.swe.graph :as graph]
            [observatory.swe.programs :as programs :refer [composed current-edition policy prepare-frontier]]
            [observatory.trace :as trace]
            [propagators.compiler-2.session.host :as host]
            [search.adapter :as search]
            [search.live :as live]
            [world.primitives :as world])
  (:import [java.util.concurrent Callable Executors ExecutorService Future]))

(defn- pending [cursor]
  (mapv (fn [{:keys [ticket checkpoint]}]
          (let [{:keys [kind target]} (get-in cursor [:machine :waiting ticket :state :request])]
            {:role (:id target) :kind kind :ticket (str ticket) :checkpoint (str checkpoint)}))
        (search/requests cursor)))

(defn- report [cursor events]
  (let [machine (:machine cursor)]
    {:status (:status machine) :pending (pending cursor) :steps events
     :support (count (:evidence (last (:observations (first (:answers machine))))))}))

(defn- advance [cursor]
  (let [events (atom [])
        next-state (controller/drain cursor (fn [type fields] (swap! events conj (assoc fields :type type)))
                                     (volatile! {:peak-checkpoints 0 :peak-futures 0}))]
    [next-state (report next-state @events)]))

(defn- traced [f]
  (let [events (atom [])
        emit #(swap! events conj (assoc %2 :type %1))]
    (binding [search/*event* (fn [kind state]
                               (when (= kind :schedule) (controller/emit-step! emit state)))]
      [(f) @events])))

(defn- reply [transport {:keys [id messages deadline]}]
  (try
    (let [v (transport {:id id :messages messages :deadline-at-ms deadline
                        :cancelled? #(.isInterrupted (Thread/currentThread))})]
      (select-keys v [:kind :text :finish-reason :truncated? :usage]))
    (catch Exception _ {:kind :error})))

(defn- stop! [{:keys [owner jobs planners ^ExecutorService executor]}]
  (when owner (host/close! owner))
  (when jobs
    (doseq [^Future f (vals @jobs)] (.cancel f true))
    (.shutdownNow executor)
    (isolate/shutdown! planners)
    executor))

(defn- finished [jobs]
  ;; Completion time belongs to the effect. Keep the two monotonic clocks
  ;; independent by reporting only how long a result was already available.
  (let [batch (into [] (for [[key ^Future f] @jobs :when (.isDone f)]
                         (assoc (.get f) :id key)))
        now (System/nanoTime)]
    (swap! jobs #(apply dissoc % (map :id batch)))
    (mapv (fn [item]
            (-> item
                (assoc :queue-ns (- now (:finished-at item)))
                (dissoc :finished-at)))
          (sort-by :finished-at batch))))

(defn- decode-board [board]
  ;; JSON field names become keywords, but actor IDs are data. Preserve
  ;; the entire path (including any slash) when matching watches and needs.
  (let [roles #(update-keys % (fn [id] (subs (str id) 1)))]
    (-> board
        (update :done roles)
        (update :offers (fn [offers] (mapv #(update % :needs roles) offers))))))

(defn- proof-program [goal]
  ;; The delay stops before world/start. No tickets, publications, learned
  ;; facts, input boards or effect handles can enter this checkpoint.
  (delay (world/source (live/install (controller/compiler)) "seek.lain" @goal)))

(defn- proof-for [programs idle?]
  ;; Only the private interpreter's sequential solves share declarations.
  ;; Concurrent owners need separate compiler identities.
  (if idle? (:proof programs) (proof-program (:goal programs))))

(defn- seek [{:keys [goal frontier policy-source project-query]} proof capacity reserve]
  (let [reused (realized? proof)
        start (System/nanoTime)
        compiled @proof
        prepared (System/nanoTime)
        [boundary events] (traced #(live/open! compiled))]
    (try
      (let [c (live/state boundary 'swe:active)
            sampled (System/nanoTime)
            setup (policy @frontier c :configure
                          (cond-> {:reserve (or reserve 0)} capacity (assoc :capacity capacity)))
            setup (if (and project-query capacity)
                    (update setup :limits
                      (fn [limits] (@project-query {:event {:configure limits :capacity capacity}})))
                    setup)
            configured (System/nanoTime)]
        [boundary (merge (report c events) setup
                         {:program @goal :policy @policy-source :contract (:contract @frontier)
                          :opening {:reused reused :prepare (- prepared start)
                                    :sample (- sampled prepared) :configure (- configured sampled)}})])
      (catch Throwable error (host/close! boundary) (throw error)))))

(defn- handle [lib transport {:keys [frontier policy-source] :as programs} {:keys [owner jobs planners preload ^ExecutorService executor]} cursor
                {:keys [op ticket value calls source child board experiment id call event nodes target prior observations capacity revision reserve origin]}]
  (case op
    "seek" (seek programs (:proof programs) capacity reserve)
    "project" [cursor (@(:project-query programs) {:event event})]
    "dispatch" [cursor (policy @frontier cursor :next {:board (decode-board board)})]
    "reserve" [cursor {:reserved (isolate/reserve! planners preload)}]
    "react" [cursor (policy @frontier cursor :react {:event event})]
    "withdraw" [cursor (policy @frontier cursor :withdraw {:nodes nodes :target target})]
    "compare" [cursor (policy @frontier cursor :compare {:event event})]
    "judge" [cursor (policy @frontier cursor :judge {:event event})]
    "known" (let [branch (some (fn [[key task]] (when (= ticket (str key)) (:state task)))
                               (get-in cursor [:machine :waiting]))]
              (when-not branch (throw (ex-info "Stale experiment" {})))
              [cursor (policy @frontier cursor :known {:branch branch :experiment experiment})])
    "start" (do
              (when (contains? @jobs id) (throw (ex-info "Duplicate effect" {})))
              (let [work (bound-fn []
                           (let [result (if source
                                          (update (graph/plan-effect planners source (if revision :revision :explore)
                                                                     prior observations origin)
                                                  :result assoc :program @policy-source)
                                          {:result (reply transport call)})]
                             (assoc result :finished-at (System/nanoTime))))]
                (swap! jobs assoc id (.submit executor ^Callable work)))
              [cursor {:started id}])
    "poll" [cursor {:ready (finished jobs)}]
    "cancel-one" (do (when-let [^Future f (get @jobs id)] (.cancel f true))
                     (swap! jobs dissoc id) [cursor {:cancelled id}])
    "cancel" [cursor {:cancelled true}]
    "architect" (advance (search/open-flow lib (slurp (io/resource "observatory/swe/architect.lain"))))
    "replay-plan" [cursor (graph/compile-plan source (if revision :revision :explore) prior observations origin)]
    "plan" (let [{:keys [error program] :as plan} (graph/compile-plan source child)]
             (if error [cursor plan]
               (let [[next-state out] (advance (search/open-flow lib program))]
                 [next-state (merge out plan)])))
    "begin" (advance (search/open-flow lib (slurp (io/resource "observatory/swe/solve.lain"))))
    "resume" (let [request (some #(when (= ticket (str (:ticket %))) %) (search/requests cursor))]
               (when-not (and (boolean? value) request
                              (or (nil? experiment)
                                  (and (false? value) (re-matches #"[0-9a-f]{64}" experiment))))
                 (throw (ex-info "Invalid receipt" {})))
               (let [receipt (assoc request :value (or experiment value))]
                 (if owner
                   (let [[state events] (traced #(live/submit! owner 'swe:active receipt))]
                     [nil (report state events)])
                   (advance (search/resume cursor receipt)))))
    "complete" (let [batch (mapv #(future (reply transport %)) calls)]
                 [cursor {:replies (mapv deref batch)}])))

(defn- trusted-programs [lib edition goal proof]
  ;; Only local Lain resources may define a controller, including on replay.
  (let [modules (delay (programs/frontier-modules edition))]
    {:goal goal :proof proof :policy-source (delay (programs/controller-text @modules))
     :frontier (delay (prepare-frontier lib @modules))}))

(defn -main [& _]
  (let [effects (atom {})
        lib (:library (controller/prepare))
        ;; Freeze trusted source and its compiled template as a unit. Each
        ;; seek still samples a fresh goal world, tickets and proof state.
        goal (delay (composed "seek"))
        proof (proof-program goal)
        project? (= "1" (System/getenv "LAIN_FLASH_PROJECTS"))
        project-query (delay
                        (search/prepare-query
                         (search/open-flow lib
                           (mapv (fn [id] [id (slurp (io/resource (str "observatory/" id ".lain")))])
                                 ["feedback" "strategies" "teams" "scheduling"
                                  "flash/slots" "flash/policy"]))
                         :next))
        editions (into {} (for [n (range 1 (inc current-edition))] [n (trusted-programs lib n goal proof)]))
        transport (completion/completion-transport
                   {:timeout-ms 7200000 :temperature 1.0 :enable-thinking true
                    :reasoning-effort "xhigh" :max-tokens (if project? 8192 12288) :stream? true
                    :decode-response #(json/read-str % :key-fn keyword)})]
    (try
      (loop [cursors {} draining []]
        (when-let [line (read-line)]
          (let [{:keys [scope op] :as req} (json/read-str line :key-fn keyword)
                session (get @effects scope)
                edition (if (= "seek" op) (get req :edition current-edition)
                                          (get session :edition current-edition))
                programs (or (get editions edition) (throw (ex-info "Unknown policy edition" {})))
                draining (filterv #(not (.isTerminated ^ExecutorService %)) draining)
                idle? (and (empty? @effects) (empty? cursors) (empty? draining))
                ready? (= op "ready")
                [next-state out] (if ready?
                                   [nil {:idle idle?}]
                                   (handle lib transport
                                           (cond-> programs
                                             project? (assoc :project-query project-query)
                                             (= "seek" op) (assoc :proof (proof-for programs idle?))) session
                                           (if-let [owner (:owner session)]
                                             (live/state owner 'swe:active)
                                             (get cursors scope)) req))
                completed? (= "completed" (some-> (:status out) name))
                ;; Stateless calls such as replay-plan return no new cursor.
                ;; A nil entry would keep an otherwise idle interpreter leased.
                updated (cond ready? cursors
                              (or session (nil? next-state) completed? (#{"cancel" "seek"} op)) (dissoc cursors scope)
                              :else (assoc cursors scope next-state))
                retired (when (or completed? (#{"cancel" "seek"} op))
                          (swap! effects dissoc scope)
                          (stop! session))]
            (when (= op "seek")
              (let [{:keys [planner-idle planner-uses prepare-planner]} (:limits out)]
                (swap! effects assoc scope {:owner next-state :edition edition :jobs (atom {})
                                            :preload (true? prepare-planner)
                                            :executor (Executors/newCachedThreadPool)
                                            :planners (isolate/pool planner-idle planner-uses
                                                        (System/getProperty "observatory.compiler"))})))
            (println (trace/encode out))
            (flush)
            (recur updated (cond-> draining retired (conj retired))))))
      (finally
        (doseq [session (vals @effects)] (stop! session))
        (shutdown-agents)))))
