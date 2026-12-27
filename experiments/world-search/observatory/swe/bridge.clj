(ns observatory.swe.bridge
  "Keep ticket ownership, TTMS verification and DDB inside the Lain cursor."
  (:require [clojure.java.io :as io]
            [clojure.data.json :as json]
            [lain-harness.completion :as completion]
            [lain-harness.model-trace :as model-trace]
            [observatory.allocation :as allocation]
            [observatory.allocation-pool :as pool]
            [observatory.solve-port :as port]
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
            (cond-> {:role (:id target) :kind kind :ticket (str ticket) :checkpoint (str checkpoint)}
              (= :effect kind) (assoc :instruction (:instruction target)))))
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

(defn- bounded-transport [settings]
  (let [send! (completion/completion-transport settings)]
    (fn [{:keys [output] :as request}]
      (if output
        (do
          (when-not (and (pos-int? output) (<= output (:max-tokens settings)))
            (throw (ex-info "Generation limit exceeds configured ceiling" {})))
          ((completion/completion-transport (assoc settings :max-tokens output)) (dissoc request :output)))
        (send! (dissoc request :output))))))

(defn- reply [transport {:keys [id messages deadline request-uuid output]}]
  (try
    (let [v (transport {:id id :messages messages :deadline-at-ms deadline :request-uuid request-uuid
                        :output (when request-uuid output)
                        :cancelled? #(.isInterrupted (Thread/currentThread))})]
      (select-keys v [:kind :text :finish-reason :truncated? :usage]))
    (catch Exception _ {:kind :error})))

(defn- begin-turns [^ExecutorService executor open!]
  ;; Only the bridge owner publishes the port. No role, model call or
  ;; observation can be dispatched by this background initialization.
  (.submit executor
    ^Callable (bound-fn []
                (let [start (System/nanoTime)
                      turns (open!)]
                  (when-not (fn? (:compose turns))
                    (throw (ex-info "Missing counted turn port" {})))
                  [turns (- (System/nanoTime) start)]))))

(defn- finish-turns! [solver]
  (when-let [^Future job (:turn-start @solver)]
    (let [start (System/nanoTime)
          [turns elapsed] (.get job)
          wait (- (System/nanoTime) start)]
      (swap! solver #(assoc (dissoc % :turn-start) :turns turns))
      {:turns-ns elapsed :turn-wait-ns wait})))

(defn- stop! [{:keys [owner jobs planners solver preparation ^ExecutorService executor]}]
  (let [active (when solver @solver)]
    (try
      (try (when active
             (try (finish-turns! solver)
                  (finally (port/close! @solver))))
           (finally
             ;; A cancelled seek may never have opened its solver.
             (when-let [workers (or (:workers preparation) (:workers active))]
               (isolate/shutdown! workers))))
      (finally
        (try (when owner (host/close! owner))
             (finally
               (when jobs
                 (doseq [^Future f (vals @jobs)] (.cancel f true))
                 (.shutdownNow executor)
                 (isolate/shutdown! planners))))))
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

;; The catalog contains trusted installed resources only. Agent sources
;; continue to use the isolated allocation worker.
(defn- application [session selection]
  (if (nil? selection)
    (world/library session "observatory/deepswe/combined.lain")
    (let [modules (json/read-str selection)]
      (when-not (and (vector? modules) (<= 1 (count modules) 16)
                     (every? #(and (vector? %) (= 2 (count %)) (every? string? %)) modules)
                     (apply distinct? (map first modules)))
        (throw (ex-info "Invalid installed portfolio" {})))
      (reduce
        (fn [s [file digest]]
          (when-not (re-matches #"observatory/(?:[a-z][a-z0-9_-]*/)*[a-z][a-z0-9_-]*\.lain" file)
            (throw (ex-info "Invalid portfolio module" {})))
          (let [source (slurp (io/resource file) :encoding "UTF-8")
                hash (.digest (java.security.MessageDigest/getInstance "SHA-256")
                              (.getBytes ^String source "UTF-8"))]
            (when-not (= digest (format "%064x" (java.math.BigInteger. 1 hash)))
              (throw (ex-info "Portfolio module changed" {:module file})))
            (world/source s file source)))
        session modules))))

(defn- portfolio-program [lib]
  (delay
    (application
      (reduce world/library (live/install (or lib (controller/compiler)))
              ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
               "observatory/workspaces.lain" "observatory/portfolio_runner.lain"])
      (System/getenv "OBS_PORTFOLIO_MODULES"))))

(defn- allocation-workers []
  (isolate/pool 1 8 (System/getProperty "observatory.compiler")))

(defn- prepare! [limits]
  ;; No solve inputs, model route or agent source cross this boundary.
  (when (or (true? (:prepare-allocation limits)) (true? (:prepare-turns limits)))
    (let [workers (allocation-workers)]
      (try
        (cond-> {:workers workers
                 :reserved (and (true? (:prepare-allocation limits)) (isolate/reserve! workers :history))}
          (true? (:prepare-turns limits)) (assoc :prepare-turns true))
        (catch Throwable error (isolate/shutdown! workers) (throw error))))))

(defn- renew! [setup-query {:keys [workers rt]} {:keys [status issued remaining]}]
  ;; The owner has already committed the order. The meter sees only
  ;; counts. An optional restoration uses that exact accepted callback.
  (when workers
    (let [{:keys [capacity idle busy]} @workers]
      (when (and capacity (empty? idle) (empty? busy))
        (let [callback (when rt (:callback @(:author rt)))
              event {:renewal (cond-> {:status status :issued (count issued) :remaining (or remaining 0)}
                                callback (assoc :history (count (:origin callback))))}
              limits (setup-query event)]
          (when (true? (:prepare-allocation limits))
            (if-let [checkpoint (when (and callback (true? (:restore-allocation limits)))
                                  (allocation/declaration-input (:prepared rt) callback))]
              (if (isolate/reserve! workers :history checkpoint) :restoring false)
              (isolate/reserve! workers :history))))))))

(defn- portfolio! [{:keys [portfolio setup-query]} capacity]
  (when-not (and setup-query (pos-int? capacity))
    (throw (ex-info "Expected a metered port and positive capacity" {})))
  (let [start (System/nanoTime)
        limits (setup-query (cond-> {:configure {:planner-idle 0 :planner-uses 8} :capacity capacity}
                              (= "1" (System/getenv "OBS_COUNTED_TURNS"))
                              (assoc :counted-portfolio true)))
        prep (prepare! limits)
        configured (System/nanoTime)]
    (try
      (let [compiled @portfolio
            prepared (System/nanoTime)
            [owner events] (traced #(live/open! compiled))]
        (try
          (let [state (live/state owner 'portfolio:active)]
            [owner (assoc (report state events) :limits limits
                          :preparation (select-keys prep [:reserved])
                          :opening {:configure (- configured start) :prepare (- prepared configured)
                                    :sample (- (System/nanoTime) prepared)}) prep])
          (catch Throwable error (host/close! owner) (throw error))))
      (catch Throwable error
        (when-let [workers (:workers prep)] (isolate/shutdown! workers))
        (throw error)))))

(defn- selection? [{:keys [codes choices]} value]
  ;; A receipt selects zero or more distinct positions from this ticket.
  ;; Use single ASCII characters so the wire positions agree across runtimes.
  (and (string? codes) (re-matches #"[!-~]+" codes)
       (= (count codes) (count (set codes)))
       (vector? choices) (<= (count choices) (count codes))
       (every? world/scalar? choices) (= (count choices) (count (set choices)))
       (string? value) (<= (count value) (count choices))
       (= (count value) (count (set value)))
       (every? (set (take (count choices) codes)) value)))

(defn- effect-value? [cursor request value]
  (let [target (get-in cursor [:machine :waiting (:ticket request) :state :request :target])]
    (case (get-in target [:instruction :type])
      "boolean" (boolean? value)
      "choice" (and (world/scalar? value) (some #{value} (get-in target [:instruction :choices])))
      "selection" (selection? (:instruction target) value)
      "exit" (and (integer? value) (<= -255 value 255))
      "count" (and (integer? value) (<= -2 value 12))
      "allocation" (or (#{"timed" "recoverable"} value) (and (integer? value) (<= -2 value 12)))
      "digest" (and (string? value) (re-matches #"[0-9a-f]{64}" value))
      "patch" (and (string? value) (or (= value "empty") (re-matches #"[0-9a-f]{64}" value)))
      "role" (and (string? value) (re-matches #"[a-z][a-z-]{0,40}" value))
      false)))

(defn- seek [{:keys [goal frontier policy-source setup-query]} proof capacity reserve]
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
            setup (if (and setup-query capacity)
                    (update setup :limits
                      (fn [limits] (setup-query {:configure limits :capacity capacity})))
                    setup)
            configured (System/nanoTime)]
        [boundary (merge (report c events) setup
                         {:program @goal :policy @policy-source :contract (:contract @frontier)
                          :opening {:reused reused :prepare (- prepared start)
                                    :sample (- sampled prepared) :configure (- configured sampled)}})])
      (catch Throwable error (host/close! boundary) (throw error)))))

(defn- handle [lib transport {:keys [frontier policy-source] :as programs} {:keys [owner run jobs planners preload solver ceiling preparation ^ExecutorService executor]} cursor
                {:keys [op ticket value calls source child board experiment id call event nodes target prior observations capacity revision reserve origin lease] :as input}]
  (let [active (when solver
                 (when (#{"remember" "retract" "view-trial" "start"} op)
                   (finish-turns! solver))
                 @solver)]
    (when (and active (:sealed @(get-in active [:rt :board]))
               (not (#{"poll" "cancel"} op)))
      (throw (ex-info "Only terminal receipts can follow verification" {})))
    (when (and active (#{"complete" "cancel-one" "plan" "begin" "architect" "seek"} op))
      (throw (ex-info "Effect outside the solve port" {})))
    (case op
    "seek" (case (:runner input)
             nil (seek programs (:proof programs) capacity reserve)
             "portfolio" (portfolio! programs capacity))
    "solve" (do
              (when-not (and owner (nil? active) (empty? @jobs))
                (throw (ex-info "Expected a fresh solve" {})))
              (let [workers (or (:workers preparation) (allocation-workers))
                    first-worker (atom nil)
                    query (fn [request]
                            (let [reply (isolate/pooled-query! workers request)]
                              (when (= 1 (:use reply))
                                (compare-and-set! first-worker nil
                                  (select-keys reply [:reserved :prepared-ns :startup-ns
                                                      :restore-ns :restore-wait-ns])))
                              (:answer reply)))
                    start (System/nanoTime)
                    parallel (and (:counted input) (:prepare-turns preparation))
                    open! #((:open-turns programs) (:roles input) query)
                    turns (when (and (:counted input) (not parallel)) (open!))
                    archive (System/nanoTime)
                    session (port/open! {:prepared @(:allocator programs)
                                         :objective {:owner owner :run run :target "integrated"}
                                         :capacity ceiling :roles (:roles input) :remaining (:turns input)
                                         :provider (pool/open ceiling)
                                         :abortable (true? (:abortable input))
                                         :query! query
                                         :invoke #(reply transport (assoc %1 :request-uuid %2))})]
                (reset! solver (assoc session :workers workers :turns turns :executor executor
                                      :first-worker first-worker))
                (when parallel
                  (swap! solver assoc :turn-start (begin-turns executor open!)))
                [cursor (cond-> {:opened true :counted (boolean (:counted input)) :ledger (port/events! session)}
                          preparation (assoc :preparation
                                        (cond-> {:open-ns (- (System/nanoTime) archive)
                                                 :reserved (:reserved preparation)}
                                          parallel (assoc :preparing-turns true)
                                          (not parallel) (assoc :turns-ns (- archive start)))))]))
    "remember" [cursor ((get-in active [:turns :remember]) (:entry input))]
    "retract" [cursor ((get-in active [:turns :withdraw]) (:ids input))]
    "view-trial" [cursor ((get-in active [:turns :trial]) input)]
    "propose" [cursor (port/propose! active input)]
    "order" (let [decision (port/schedule! active input)
                  ;; A lease is a promise. Join before exposing it to the caller.
                  timing (finish-turns! solver)
                  renewal (renew! (:setup-query programs)
                                  (when preparation (assoc preparation :rt (:rt active))) decision)
                  worker (first (reset-vals! (:first-worker active) nil))]
              [cursor (cond-> (port/owner-reply! decision active)
                        (some? renewal) (assoc :renewed (boolean renewal))
                        (= :restoring renewal) (assoc :restoring true)
                        (and preparation worker) (assoc :preparation (merge worker timing))
                        (and timing (not worker)) (assoc :turn-setup timing))])
    "brief" (do
              (when-not active (throw (ex-info "No solve session" {})))
              [cursor (@(:briefing programs) (select-keys input [:board :receipt]))])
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
    "start" (if active
              [cursor (port/start! active lease call)]
              (do
              (when (contains? @jobs id) (throw (ex-info "Duplicate effect" {})))
              (let [work (bound-fn []
                           (let [result (if source
                                          (update (graph/plan-effect planners source (if revision :revision :explore)
                                                                     prior observations origin)
                                                  :result assoc :program @policy-source)
                                          {:result (reply transport call)})]
                             (assoc result :finished-at (System/nanoTime))))]
                (swap! jobs assoc id (.submit executor ^Callable work)))
              [cursor {:started id}]))
    "poll" [cursor (if active (assoc (port/poll! active) :ledger (port/events! active))
                       {:ready (finished jobs)})]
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
               (when-not (and request
                              (if (= run 'portfolio:active)
                                (and (nil? experiment) (effect-value? cursor request value))
                                (and (boolean? value)
                                     (or (nil? experiment)
                                         (and (false? value) (re-matches #"[0-9a-f]{64}" experiment))))))
                 (throw (ex-info "Invalid receipt" {})))
               (let [receipt (assoc request :value (or experiment value))]
                 (if owner
                   (let [[state events] (traced #(live/submit! owner run receipt))]
                     [nil (cond-> (report state events)
                            (and active (= :completed (get-in state [:machine :status])))
                            (-> (assoc :verification (port/verify! active)) (port/owner-reply! active)))])
                   (advance (search/resume cursor receipt)))))
    "complete" (let [batch (mapv #(future (reply transport %)) calls)]
                 [cursor {:replies (mapv deref batch)}]))))

(defn- trusted-programs [lib edition goal proof]
  ;; Only local Lain resources may define a controller, including on replay.
  (let [modules (delay (programs/frontier-modules edition))]
    {:goal goal :proof proof :policy-source (delay (programs/controller-text @modules))
     :frontier (delay (prepare-frontier lib @modules))}))

(defn- leased-transport! [settings ceiling idle? {:keys [scope runner capacity meter-port]}]
  ;; Only the trusted serial owner may bind a new local meter at seek.
  ;; The model, tools and authored network never receive this operation.
  (when-not (and idle? (= runner "portfolio") (= capacity ceiling)
                 (string? scope) (re-matches #"[0-9a-f]{32}" scope)
                 (pos-int? meter-port) (< meter-port 65536) (not= 18320 meter-port))
    (throw (ex-info "Invalid metered interpreter lease" {})))
  (let [root (io/file (System/getenv "LAIN_MODEL_TRACE_DIR") scope)
        endpoint (str "http://127.0.0.1:" meter-port "/v1")
        send! (bounded-transport (assoc settings :endpoint endpoint))]
    (when-not (.mkdirs root) (throw (ex-info "Trace scope already exists" {})))
    {:trace-root root
     :transport (fn [request] (binding [model-trace/*directory* root] (send! request)))}))

(defn -main [& _]
  (let [effects (atom {})
        lib (controller/compiler)
        ;; Freeze trusted source and its compiled template as a unit. Each
        ;; seek still samples a fresh goal world, tickets and proof state.
        goal (delay (composed "seek"))
        proof (proof-program goal)
        portfolio (portfolio-program lib)
        project? (= "1" (System/getenv "LAIN_FLASH_PROJECTS"))
        project-query (delay
                        (search/prepare-query
                         (search/open-flow lib
                           (mapv (fn [id] [id (slurp (io/resource (str "observatory/" id ".lain")))])
                                 ["feedback" "strategies" "teams" "scheduling"
                                  "flash/width" "flash/slots" "flash/policy"]))
                         :next))
        editions (into {} (for [n (range 1 (inc current-edition))] [n (trusted-programs lib n goal proof)]))
        allocator (delay (allocation/prepare lib))
        briefing (delay
                   (search/prepare-query
                     (search/open-flow (world/library lib "observatory/flash/revision.lain")
                                       "(flow:machine (data:record :next revision:query))")
                     :next))
        fixture (System/getenv "OBS_FIXTURE_PORT")
        meter (System/getenv "OBS_INFERENCE_PORT")
        leased? (= "lease" meter)
        address (when-not leased? (or meter fixture))
        ceiling (when meter (Long/parseLong (System/getenv "OBS_INFERENCE_SLOTS")))
        output (if meter (Long/parseLong (or (System/getenv "OBS_INFERENCE_OUTPUT") "12288"))
                   (if project? 8192 12288))
        _ (when-not (< 0 output 131072)
            (throw (ex-info "Invalid completion allowance" {})))
        _ (when (and meter (or fixture project? (not (<= 1 ceiling 4))))
            (throw (ex-info "Incompatible inference profiles" {})))
        measured-query (delay
                         (search/prepare-query
                           (search/open-flow lib
                             (mapv (fn [id] [id (slurp (io/resource (str "observatory/" id ".lain")))])
                                   ["teams" "meter_limits"]))
                           :next))
        settings (cond-> {:timeout-ms 7200000 :temperature 1.0 :enable-thinking true
                    :reasoning-effort "xhigh" :max-tokens output :stream? true
                    :decode-response #(json/read-str % :key-fn keyword)}
                   address (assoc :endpoint (str "http://127.0.0.1:" (Long/parseLong address) "/v1")))
        transport (when-not leased? (bounded-transport settings))
        selection (delay ((requiring-resolve 'observatory.turn/prepare) lib))
        open-turns (fn [session roles query]
                     ((requiring-resolve 'observatory.turn/session!) @selection roles
                      (assoc settings :trace-root (:trace-root session)) query))]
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
                _ (when (or (and (contains? req :meter-port) (not (and leased? (= "seek" op))))
                            (and leased? (not (or ready? (= "seek" op) (= "cancel" op) session))))
                    (throw (ex-info "Missing or stale meter scope" {})))
                lease (when (and leased? (= "seek" op))
                        (leased-transport! settings ceiling idle? req))
                [next-state out preparation] (if ready?
                                   [nil {:idle idle?}]
                                   (handle lib (or (:transport session) transport)
                                           (cond-> (assoc programs :allocator allocator :briefing briefing
                                                          :open-turns (partial open-turns session))
                                             project? (assoc :project-query project-query
                                                             :setup-query #(@project-query {:event %}))
                                             meter (assoc :setup-query
                                                     #(@measured-query {:event (assoc % :ceiling ceiling)}))
                                             (= "seek" op) (assoc :proof (proof-for programs idle?)
                                                                  :portfolio (if idle? portfolio (portfolio-program nil)))) session
                                           (if-let [owner (:owner session)]
                                             (live/state owner (:run session))
                                             (get cursors scope)) req))
                out (cond-> out lease (assoc :trace-scope scope))
                completed? (= "completed" (some-> (:status out) name))
                ;; A verified proof can precede physical release. The owner
                ;; can drain outstanding leases without publishing late data.
                settling? (and meter completed? (:verification out)
                               (seq @(get-in @(:solver session) [:pending])))
                ;; Stateless calls such as replay-plan return no new cursor.
                ;; A nil entry would keep an otherwise idle interpreter leased.
                updated (cond ready? cursors
                              (or session (nil? next-state) completed? (#{"cancel" "seek"} op)) (dissoc cursors scope)
                              :else (assoc cursors scope next-state))
                retired (when (or (and completed? (not settling?)) (#{"cancel" "seek"} op))
                          (swap! effects dissoc scope)
                          (stop! session))]
            (when (= op "seek")
              (let [{:keys [planner-idle planner-uses prepare-planner]} (:limits out)]
                (swap! effects assoc scope (merge lease {:owner next-state :edition edition :jobs (atom {})
                                            :run (if (= "portfolio" (:runner req)) 'portfolio:active 'swe:active)
                                            :solver (atom nil) :preparation preparation :ceiling (get-in out [:limits :agents])
                                            :preload (true? prepare-planner)
                                            :executor (Executors/newCachedThreadPool)
                                            :planners (isolate/pool planner-idle planner-uses
                                                        (System/getProperty "observatory.compiler"))}))))
            (println (trace/encode out))
            (flush)
            (recur updated (cond-> draining retired (conj retired))))))
      (finally
        (doseq [session (vals @effects)] (stop! session))
        (shutdown-agents)))))
