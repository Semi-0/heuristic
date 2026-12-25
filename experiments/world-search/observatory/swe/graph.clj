(ns observatory.swe.graph
  "Only the isolated worker interprets generated source. The controller sees checked data."
  (:require [clojure.string :as str]
            [observatory.controller :as controller]
            [observatory.isolate :as isolate]
            [observatory.tasks :as tasks]))

(defn- check [ok reason]
  (when-not ok (throw (ex-info reason {:invalid-plan true}))))

(defn- events? [events]
  (and (vector? events) (= (count events) (count (set events)))
       (every? #{"finding" "proposal" "trial" "accepted" "passed"
                 "refutation" "rejected" "inconclusive"} events)))

(defn- valid-match? [{:keys [on match] :as watch}]
  (or (not (contains? watch :match))
      (and (= ["trial"] on) (map? match) (= #{:exit} (set (keys match)))
           (integer? (:exit match)) (<= -255 (:exit match) 255))))

(defn- dependencies [job mode]
  ;; Check every edge together for cycles and duplicate or foreign names.
  ;; Keep the original edge types in the plan returned to the scheduler.
  (let [plain (dissoc job :priority :upon :tool)]
    (when (contains? job :tool)
      (check (and (= mode :explore) (string? (:tool job))
                  (re-matches #"[a-z][a-z-]{0,40}" (:tool job))
                  (not (contains? job :priority))
                  (re-matches #"(?:patch|draft|evidence(?:-[a-z-]+)?)" (first (:owns job))))
             "A tool job needs one patch, draft or evidence port and an operation name. Omit priority ranks."))
    (if-not (contains? job :upon)
      plain
      (let [{:keys [roles on sample grace-ms] :as condition} (:upon job)
            gated? (contains? job :tool)]
        (check (and (= mode :explore) (map? condition) (valid-match? condition)
                    (if gated?
                      (and (= #{:roles :on :grace-ms} (set (keys (dissoc condition :match :sample))))
                           (integer? grace-ms) (<= 0 grace-ms 7200000)
                           (or (not (contains? condition :sample)) (events? [sample])))
                      (= #{:roles :on} (set (keys (dissoc condition :match)))))
                    (vector? roles) (<= 1 (count roles) 2) (events? on) (seq on)
                    (vector? (:needs job)))
               "Expected one or two sibling providers, events and a bounded grace for tool jobs.")
        (update plain :needs into roles)))))

(defn validate [tree child?]
  (let [jobs (vec (flatten (if (vector? tree) tree [tree])))
        ports (mapcat :owns jobs)]
    (check (if child? (<= 1 (count jobs) 3) (<= 3 (count jobs) 6))
           "Use 3 to 6 jobs at the root and 1 to 3 jobs in a child plan.")
    (check (every? #(and (= 1 (count (:owns %))) (not (#{"owner" "grade" "session"} (:id %)))) jobs)
           "Each job owns exactly one port. The name owner is reserved.")
    (check (every? #(and (string? %) (re-matches #"(?:patch|draft|(?:probe|guard|evidence)(?:-[a-z-]+)?)" %)) ports)
           "Use patch, draft, probe, guard or evidence ports with unique names.")
    (doseq [job jobs :when (contains? job :priority)]
      (check (and (= child? :explore) (tasks/priority? (:priority job)))
             "Expected priority ranks of 0 through 3 for open, verify and repair."))
    (let [by-id (into {} (map (juxt :id identity)) jobs)
          ordered (tasks/jobs {:ports (zipmap ports (repeat {}))} (mapv #(dependencies % child?) jobs))
          waves (mapv (fn [wave] (mapv #(by-id (:id %)) wave)) ordered)
          patch (some #(when (= ["patch"] (:owns %)) %) jobs)]
      (cond
        (= child? :explore) nil
        child? (check (not-any? #{"patch" "draft"} ports) "Child plans return checks or evidence only.")
        :else
        (do
          (check (and patch (some #(str/starts-with? % "probe") ports))
                 "Include a patch and at least one failing regression probe.")
          (check (some #(> (count %) 1) waves) "Expose independent jobs to run in parallel.")
          ;; In a validated DAG, a unique sink has every other node as an ancestor.
          (let [dependencies (set (mapcat :needs jobs))]
            (check (= [patch] (remove #(dependencies (:id %)) jobs))
                   "The patch must depend on every other job, directly or transitively."))))
      (cond-> {:waves waves}
        (not= child? :explore)
        (assoc :program (controller/source waves {:operation :delegate :external-deadlines? true}))))))

(defn- checked-wake [graph child? wake]
  (let [events (if (map? wake) (:on wake) wake)
        limit (:limit-ms wake)]
    (check (and (= child? :explore) (events? events))
           "Expected distinct observation names in wake-on.")
    (when (map? wake)
      (check (valid-match? wake) "Expected a trial exit code between -255 and 255 in wake-on.")
      (check (or (= #{:on} (set (keys (dissoc wake :match))))
                 (and (= #{:on :limit-ms :drop} (set (keys (dissoc wake :match))))
                      (integer? limit) (<= 1 limit 7200000)
                      (or (some #(= (:drop wake) (:id %)) (mapcat identity (:waves graph)))
                          (some #{(:drop wake)} (:carry graph)))))
             "Expected a wake-on limit of 1 to 7200000 ms and a helper in this plan."))
    (cond-> (assoc graph :wake events)
      (:match wake) (assoc :match (:match wake))
      limit (assoc :deadline (select-keys wake [:drop :limit-ms])))))

(defn- checked-return [{:keys [reused] :as answer} child?]
  ;; A handler without new jobs can yield or subscribe to existing work.
  (check (and (= child? :explore) (boolean? reused) (vector? (:plan answer)))
         "Only a resumed network can return control.")
  (let [plain (dissoc answer :plan :reused :phases-ns :screen)
        fields (set (keys (if (contains? plain :carry)
                            (dissoc plain :carry :wake :continuation :margin-ms)
                            plain)))]
    (check (or (empty? fields) (= fields #{:basis :retained}))
           "Unexpected work on return to author.")
    {:waves []}))

(defn- checked-screen [trace observations]
  (let [available (set (map :id (:timeline observations)))]
    (check (and (vector? trace) (<= 1 (count trace) 8)
                (= (count trace) (count (set (map :id trace)))))
           "Expected distinct observations for hypothesis comparisons.")
    (reduce (fn [n {:keys [id results] :as row}]
              (check (and (map? row) (= #{:id :results} (set (keys row)))
                          (integer? id) (available id) (vector? results)
                          (<= 1 (count results) 12) (or (nil? n) (= n (count results)))
                          (every? #{-1 0 1} results))
                     "Invalid hypothesis observations or alternatives.")
              (count (remove #{-1} results))) nil trace)
    trace))

(defn- checked-plan [{:keys [plan trials retained wake inputs basis carry screen] :as answer} child? observations]
  (cond-> (if (= [] plan)
            (checked-return answer child?)
            (validate plan child?))
    (contains? answer :screen)
    (assoc :screen (do (check (and (= child? :explore) (boolean? (:reused answer)))
                              "Only a resumed network can report a hypothesis comparison.")
                       (checked-screen screen observations)))
    (contains? answer :carry)
    (assoc :carry
           (do (check (and (= child? :explore) (boolean? (:reused answer))
                           (true? (:continuation answer))
                           (let [events (if (map? wake) (:on wake) wake)]
                             (and (events? events) (seq events)))
                           (vector? carry) (<= 1 (count carry) 8)
                           (= (count carry) (count (set carry)))
                           (every? #(and (string? %) (re-matches #"[a-z][a-z-]{0,40}" %)) carry))
                      "Continuing a watch needs a handler, events and distinct previous job names.")
               carry))
    (contains? answer :basis)
    (assoc :basis
           (let [ids (if (integer? basis) [basis] basis)
                 seen (set (map :id (:timeline observations)))]
             (check (and (= child? :explore) (boolean? (:reused answer))
                         (vector? retained) (seq retained)
                         (vector? ids) (<= (if (integer? basis) 1 2) (count ids) 8)
                         (= (count ids) (count (set ids)))
                         (every? #(and (integer? %) (seen %)) ids))
                    "A learned strategy needs source and distinct observations from this wake.")
             basis))
    (:continuation answer)
    (assoc :continuation
           (do (check (and (= child? :explore) (contains? answer :wake))
                      "A continuation needs an exploratory split and wake-on.")
               true))
    (contains? answer :margin-ms)
    (assoc :margin-ms
           (let [margin (:margin-ms answer)]
             (check (and (:continuation answer) (integer? margin) (<= 0 margin 7200000))
                    "Expected a follow-up margin of 0 to 7200000 ms.")
             margin))
    (contains? answer :wake) (checked-wake child? wake)
    (and (= child? :explore) (some? retained))
    (assoc :retained retained)
    (contains? answer :inputs)
    (assoc :inputs
           (let [ids (set (map :id (:timeline observations)))]
             (check (and (= child? :explore) (seq ids) (vector? inputs) (#{0 2} (count inputs))
                         (every? #(and (integer? %) (ids %)) inputs))
                    "trial-inputs must be empty or name two observations from this briefing.")
             inputs))
    (and (= child? :explore) (some? trials))
    (assoc :trials
           (do (check (and (vector? trials) (<= 1 (count trials) 12)
                           (every? #(and (integer? %) (<= 0 % 9007199254740991)) trials))
                      "trial-results must contain 1 to 12 nonnegative costs.")
               trials))))

(defn- checked-revision [{:keys [ranks actions]} observations]
  (let [n (:checks observations)
        row? #(and (vector? %) (= (count %) n)
                   (every? (fn [r] (and (integer? r) (<= 0 r 255))) %))]
    (check (and (integer? n) (<= 2 n 12)
                (or (row? ranks)
                    (and (map? ranks) (= #{:after} (set (keys ranks)))
                         (vector? (:after ranks)) (= (inc n) (count (:after ranks)))
                         (every? row? (:after ranks))))
                (vector? actions) (<= 1 (count actions) 16))
           "Invalid check ranking."))
  {:ranks ranks :actions actions :waves []})

(defn- evaluate! [pool request]
  ;; A failed child must not tear down the bridge or provide a proof.
  (try (isolate/pooled-query! pool request)
       (catch InterruptedException e (throw e))
       (catch Exception e
         {:answer {:error (case (:reason (ex-data e))
                            :worker-timeout "Isolated planner timed out"
                            :worker-exited "Isolated planner exited"
                            "Isolated planner unavailable")}})))

(defn plan-effect [pool text child? prior observations & [origin]]
  (if-not (and (string? text) (<= 1 (count text) 32768))
    {:result {:error "Expected a Lain plan of at most 32768 characters."}}
    (let [revision (= child? :revision)
          {:keys [answer use reserved startup-ns prepared-ns precompiled]} (evaluate! pool
            (cond-> {:plan text :prior prior :observations observations :revision revision :timed? true}
              origin (assoc :origin origin)))]
      (cond-> {:sandbox-use use
               :result (if-let [error (:error answer)]
                         {:error error}
                         (try (if revision (checked-revision answer observations) (checked-plan answer child? observations))
                              (catch Exception e {:error (or (ex-message e) "Invalid job graph")})))}
        reserved (assoc :reserved true)
        precompiled (assoc :precompiled true)
        (:phases-ns answer) (assoc :phases-ns (assoc (:phases-ns answer) :startup startup-ns)
                                   :prepared-ns prepared-ns)
        (contains? answer :reused) (assoc :reused (:reused answer))))))

(defn compile-plan [text child? & [prior observations origin]]
  ;; Replay and protocol 2 always recompile in a separate process.
  (:result (plan-effect (isolate/pool 0 1) text child? prior observations origin)))
