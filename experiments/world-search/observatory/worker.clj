(ns observatory.worker
  "Pure child-side compilation. No HTTP, verifier expectations or native imports."
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io]
            [world.primitives :as w]
            [world.program :as program]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.session :as session]
            [world.rows :as rows]
            [world.source :as source]))

(defn- load-text [base text]
  (try (w/extend base {:op :load :source text})
       (catch clojure.lang.ExceptionInfo e
         ;; A rejected declaration may collide with a primitive that
         ;; isn't listed among the author's source bindings.
         (let [used (when (= :load (:op (ex-data e)))
                      (some (fn [label]
                              (try (w/cell-id base label) label
                                   (catch clojure.lang.ExceptionInfo _ nil)))
                            (program/names text)))]
           (if used
             (throw (ex-info (str "Choose a fresh top-level name. Already bound: " used) {} e))
             (throw e))))))

(defn- plain [x depth]
  (when (neg? depth) (throw (ex-info "Projection too deep" {})))
  (let [child #(plain % (dec depth))]
    (cond (w/scalar? x) x
          (and (map? x) (<= (count x) 12) (every? keyword? (keys x))) (update-vals x child)
          (and (vector? x) (<= (count x) 128)) (mapv child x)
          :else (throw (ex-info "Expected plain data" {})))))

(defn- portable [actions]
  ;; Only bounded, replayable source actions may leave a planner. No closures,
  ;; proof receipts, external handles or child world identities cross the pipe.
  (when-not (and (vector? actions) (<= (count actions) 16)
                 (< (count (pr-str actions)) 24000)
                 (every? (fn [{:keys [op source name] :as action}]
                           (and (string? source)
                                (case op
                                  :load (= #{:op :source} (set (keys action)))
                                  (:define :rewrite) (and (string? name)
                                                         (= #{:op :source :name} (set (keys action))))
                                  false))) actions))
    (throw (ex-info "Retention requires a bounded source history" {})))
  actions)

(defn- event-source [{:keys [id ms kind source exit] :as row}]
  (when-not (and (= #{:id :ms :kind :source} (set (keys (dissoc row :exit))))
                 (or (not (contains? row :exit))
                     (and (= kind "trial") (integer? exit) (<= -255 exit 255)))
                 (integer? id) (<= 1 id 9007199254740991)
                 (integer? ms) (<= 0 ms 9007199254740991)
                 (string? source) (re-matches #"[a-z][a-z-]{0,40}(?:/[a-z][a-z-]{0,40}){0,2}" source)
                 (string? kind) (re-matches #"[a-z][a-z-]{0,40}" kind))
    (throw (ex-info "Invalid experiment observation" {})))
  (str " (data:record :id " id " :ms " ms " :source " (pr-str source) " :kind " (pr-str kind)
       (when (some? exit) (str " :exit " exit)) ")"))

(defn- event-vector [events]
  (when-not (and (vector? events) (<= 1 (count events) 8)
                 (apply < (map :id events)) (apply <= (map :ms events)))
    (throw (ex-info "Expected ordered experiment observations" {})))
  (str "(data:vector" (apply str (map event-source events)) ")"))

(defn- library [[s frame] path]
  ;; Give each library its own lexical parent for network applications.
  ;; Nested worlds inherit the actual bindings, including pending ports.
  (program/install s frame path (slurp (io/resource path))))

(defn- with-events [[s frame] events]
  ;; Install before sampling the OpenSession. Every fork sees the same
  ;; inputs and retained actions stay relative to the sampled root.
  (program/install s frame "observations.lain"
    (str "(define strategy:events " (event-vector events) ")"
         "(define strategy:race-on (event:race strategy:events))")))

(defn- observation-record [observations]
  ;; Numeric observations can influence a plan but grant no access to the
  ;; running session. Nothing in this record is an effect or a proof receipt.
  (let [facts (dissoc (or observations {}) :timeline)]
    (when-not (and (map? facts) (<= (count facts) 24)
                   (every? (fn [[k v]]
                             (and (keyword? k) (nil? (namespace k))
                                  (re-matches #"[a-z][a-z-]{0,40}" (name k))
                                  (integer? v) (<= 0 v 9007199254740991)))
                           facts))
      (throw (ex-info "Expected bounded numeric observations" {})))
    (str "(data:record" (apply str (for [[k v] (sort-by key facts)] (str " " k " " v))) ")")))

(defn- with-observations [planner observations]
  (load-text planner (str "(define strategy:observations " (observation-record observations) ")")))

(defn- restore [planner prior]
  (let [actions (portable (mapv #(update % :op keyword) prior))
        literal (fn [{:keys [op source name]}]
                  (str "(data:record :op " op " :source " (pr-str source)
                       (when name (str " :name " (pr-str name))) ")"))]
    ;; This source is interpreted only by this sandbox. replay revalidates
    ;; each action against a fresh world and records the actual parent chain.
    (load-text planner
      (if (empty? actions)
        "(define strategy:prior strategy:root)"
        (str "(define strategy:prior (replay strategy:root (data:vector "
             (apply str (map literal actions)) ")))")))))

(defn- retained [planner situation]
  (let [root (:world (:value (w/observe planner "strategy:root")))
        tip (:world situation)]
    (when-not (and root tip) (throw (ex-info "Expected a retained situation" {})))
    (portable (w/diff root tip))))

(defn- project-revision [planner w n]
  ;; Evaluate the proposed network only in its child world. A fixed input
  ;; range is supplied by the supervisor. No agent-reported score is read.
  (when-not (and (integer? n) (<= 2 n 12))
    (throw (ex-info "Expected 2 to 12 check slots" {})))
  (let [root (:world (:value (w/observe planner "strategy:root")))
        tip (:world (:value (w/observe w "challenger")))
        actions (portable (w/diff root tip))
        adaptive? (some #{"rank-after"} (w/bindings tip))
        row (fn [previous]
              (mapv (fn [slot]
                      (let [expr (if adaptive? (str "(rank-after " slot " " previous ")")
                                             (str "(rank " slot ")"))
                            rank (w/evaluate tip expr)]
                        (when-not (and (integer? rank) (<= 0 rank 255))
                          (throw (ex-info "Expected integer ranks from 0 to 255" {})))
                        rank))
                    (range 1 (inc n))))
        ranks (if adaptive? {:after (mapv row (range (inc n)))} (row 0))]
    {:ranks ranks :actions actions}))

(defn- project-plan [planner w events]
  (let [o (w/observe w "accepted")
        defined? (set (w/bindings w))]
    (when-not (= :ready (:status o)) (throw (ex-info "Unresolved plan" {})))
    (cond-> {:plan (plain (:value o) 10)}
      (defined? "retain-strategy")
      (assoc :retained (retained planner (:value (w/observe w "retain-strategy"))))
      (defined? "on-wake")
      (assoc :continuation
             (do (when-not (and (defined? "wake-on")
                                (app/compiler-callable? (:value (w/observe w "on-wake"))))
                   (throw (ex-info "on-wake requires a network and wake-on" {})))
                 true))
      (defined? "wake-on")
      (assoc :wake (plain (:value (w/observe w "wake-on")) 2))
      (defined? "trial-results")
      (assoc :trials (plain (:value (w/observe w "trial-results")) 4))
      (and events (defined? "trial-inputs"))
      (assoc :inputs (plain (:value (w/observe w "trial-inputs")) 2)))))

(defn- resume-plan [root w step observations]
  ;; Bind only validated observations. The network, lexical bindings and
  ;; child situations remain in this sandbox. Never accept callback code
  ;; from the new observation or flatten the captured network.
  (let [events (:timeline observations)
        input (if (nil? events) "(data:vector)" (event-vector events))
        ;; Refer to the live Lain cell, including on a rebuilt path. A
        ;; different lexical name per step avoids recursive self-binding.
        reply (str "strategy:reply-" step)
        handler (if (= step 1) "on-wake" (str "(data:get strategy:reply-" (dec step) " :then)"))
        child (load-text w (str "(define " reply " (" handler " " input " "
                                (observation-record observations) "))"))
        {:keys [status value]} (w/observe child reply)
        more? (and (map? value) (contains? value :then))]
    (when-not (= :ready status)
      (throw (ex-info (str "Wake " step " is " (name status)
                           ". Check names and inputs in the isolated network.") {})))
    (when-not (and (map? value) (contains? value :plan)
                   (every? #{:plan :wake :retain :inputs :then :margin-ms :basis :carry :screen :trials} (keys value)))
      (throw (ex-info (str "Wake " step " needs a strategy:continue reply.") {})))
    (when (and (contains? value :margin-ms) (not more?))
      (throw (ex-info "A timing margin needs a follow-up network." {})))
    (when (and more? (not (and (contains? value :wake)
                               (app/compiler-callable? (:then value)))))
      (throw (ex-info (str "Wake " step " needs a wake rule and a network for strategy:then.") {})))
    [child (cond-> (plain (dissoc value :retain :then) 11)
             ;; A timeout with no observations has no comparison to cite.
             (and (nil? events) (= [] (:inputs value))) (dissoc :inputs)
             more? (assoc :continuation true)
             (contains? value :retain) (assoc :retained (retained root (:retain value))))]))

(defn- restore-wakes [root w history]
  ;; Only the original request and accepted wake inputs can recreate a
  ;; checkpoint. A terminal reply never supplies a subsequent handler.
  (reduce (fn [parent i]
            (let [[child reply] (resume-plan root parent i (nth history i))]
              (when-not (:continuation reply)
                (throw (ex-info "No further continuation" {})))
              child))
          w (range 1 (count history))))

(defn- evaluate-plan [planner cache {:keys [plan prior observations revision origin timed?]}]
  ;; A worker remembers at most one pure declaration checkpoint. On a
  ;; miss rebuild it from the original observations, never today's board.
  (let [start (System/nanoTime)
        history (cond (nil? origin) [] (map? origin) [origin]
                      (and (vector? origin) (<= 1 (count origin) 8) (every? map? origin)) origin
                      :else (throw (ex-info "Invalid continuation history" {})))
        initial (or (first history) observations)
        key [plan prior history]
        cached @cache
        _ (vreset! cache nil)
        hit (and (some? origin) (not revision) (= key (:key cached)))
        events (:timeline initial)
        callback? (some #{"on-wake"} (program/names plan))
        root (if hit (:root cached) (planner events callback?))
        prepared (System/nanoTime)
        bound (when-not hit (restore (with-observations root initial) prior))
        installed (System/nanoTime)
        w (if hit (:world cached) (load-text bound plan))
        ready (if (and origin (not hit))
                (do (when (or revision (not callback?) (not (:continuation (project-plan root w events))))
                      (throw (ex-info "Missing continuation" {})))
                    (restore-wakes root w history))
                w)
        loaded (System/nanoTime)
        [tip result] (cond origin (resume-plan root ready (count history) observations)
                           revision [w (project-revision root w (:checks observations))]
                           :else [w (project-plan root w events)])]
    (when (:continuation result)
      (vreset! cache {:key [plan prior (conj history observations)] :world tip :root root}))
    ;; Durations never enter observations or the captured declaration.
    (cond-> result
      origin (assoc :reused hit)
      timed? (assoc :phases-ns {:world (- prepared start) :bindings (- installed prepared)
                                :source (- loaded installed) :result (- (System/nanoTime) loaded)}))))

(defn- evaluate [base planner cache {:keys [sources expressions plan trace?] :as request}]
  (if plan
    (evaluate-plan planner cache request)
    (let [base (w/current @base)
          children (mapv #(load-text base %) sources)
          joined (reduce #(source/join base %1 %2) children)]
      (when (= :incompatible joined) (throw (ex-info "Source conflict on join" {})))
      (let [values (mapv #(w/evaluate joined %) expressions)]
        (when-not (every? #(or (and (integer? %) (<= -9007199254740991 % 9007199254740991))
                               (boolean? %) (string? %)) values)
          (throw (ex-info "Expected a JSON-compatible result" {})))
        (cond-> {:exports (w/bindings (peek children)) :bindings (w/bindings joined) :values values}
          trace? (merge (let [start (System/nanoTime)
                              graph (try
                                      (let [root "observed-result"
                                            tip (load-text joined (str "(define " root " " (first expressions) ")"))]
                                        ((requiring-resolve 'observatory.scene/capture) tip root))
                                      (catch Exception _ nil))]
                          {:scene graph :trace-ms (quot (- (System/nanoTime) start) 1000000)})))))))

(defn -main [& [preload]]
  ;; A planning-only process never needs the separate solution library.
  (let [base (delay (w/prepare))
        strategies (delay
                     (let [s (w/prepare {} [source/extension rows/extension])]
                       (library [s (session/environment s)] "observatory/strategies.lain")))
        history (delay (-> @strategies
                           (library "observatory/feedback.lain")
                           (library "observatory/history.lain")))
        cache (volatile! nil)
        planner (fn [events callback?]
                  (let [[s frame] (cond events (with-events @history events)
                                        callback? @history
                                        :else @strategies)]
                    (w/start-in s frame)))]
    ;; Only the unsampled, immutable library can be prepared early.
    ;; Every actual request starts from a fresh world or its own callback.
    (let [start (System/nanoTime)]
      (println "ready" (if (= "strategies" preload)
                         (do @strategies (- (System/nanoTime) start)) 0)))
    (flush)
    (doseq [line (line-seq (java.io.BufferedReader. *in*))]
      (let [answer (try (evaluate base planner cache (edn/read-string line))
                        (catch Exception e {:error (subs (str (ex-message e)) 0 (min 240 (count (str (ex-message e)))))}))
            text (pr-str answer)]
        (println (if (< (count text) 65536) text "{:error \"Projection too large\"}"))
        (flush)))))
