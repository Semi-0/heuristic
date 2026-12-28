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

(defn- event-source [{:keys [id ms kind source exit cap completion reasoning] :as row}]
  (when-not (and (= #{:id :ms :kind :source}
                    (set (keys (dissoc row :exit :cap :completion :reasoning))))
                 (or (not (contains? row :exit))
                     (and (#{"trial" "probe"} kind) (integer? exit) (<= -255 exit 255)))
                 (or (not= kind "probe") (contains? row :exit))
                 (or (not-any? #(contains? row %) [:cap :completion :reasoning])
                     (and (= kind "cut-action") (integer? cap) (<= 1 cap 131071)
                          (integer? completion) (<= 0 completion cap)
                          (or (not (contains? row :reasoning))
                              (and (integer? reasoning) (<= 0 reasoning completion)))))
                 (integer? id) (<= 1 id 9007199254740991)
                 (integer? ms) (<= 0 ms 9007199254740991)
                 (string? source) (re-matches #"[a-z][a-z-]{0,40}(?:/[a-z][a-z-]{0,40}){0,2}" source)
                 (string? kind) (re-matches #"[a-z][a-z-]{0,40}" kind))
    (throw (ex-info "Invalid experiment observation" {})))
  (str " (data:record :id " id " :ms " ms " :source " (pr-str source) " :kind " (pr-str kind)
       (when (some? exit) (str " :exit " exit))
       (when cap (str " :cap " cap " :completion " completion))
       (when (some? reasoning) (str " :reasoning " reasoning)) ")"))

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

(defn- roster-source [roster]
  (when-not (and (map? roster)
                 (= (set (keys (dissoc roster :unavailable :unconfirmed :authors :goals
                                       :displaced :participants :retained :reopened :consultants :clock-roles)))
                    #{:ready :running :repair :done :withdrawn})
                 (= (count (:authors roster)) (count (:goals roster)))
                 (every? #(and (vector? %) (<= (count %) 12)
                               (every? (fn [id] (and (string? id) (re-matches #"[a-z][a-z-]{0,40}" id))) %))
                         (vals roster)))
    (throw (ex-info "Invalid allocation roster" {})))
  (str " :roster (data:record"
       (apply str (for [[k roles] (sort-by key roster)]
                    (str " " k " (data:vector" (apply str (map #(str " " (pr-str %)) roles)) ")")))
       ")"))

(defn- outcome-source [{:keys [event check goals authors versions turns pass] :as row}]
  (let [id? #(and (string? %) (re-matches #"[a-z][a-z-]{0,40}" %))
        number? #(and (integer? %) (<= 1 % 9007199254740991))
        column (fn [vs] (str "(data:vector " (apply str (map #(str (pr-str %) " ") vs)) ")"))]
    (when-not (and (= (set (keys row)) #{:event :check :goals :authors :versions :turns :pass})
                   (number? event) (boolean? pass) (id? check)
                   (every? vector? [goals authors versions turns])
                   (<= 1 (count goals) 12)
                   (= (count goals) (count authors) (count versions) (count turns)
                      (count (set goals)) (count (set authors)))
                   (every? id? (concat goals authors)) (every? number? (concat versions turns)))
      (throw (ex-info "Invalid interaction outcome" {})))
    (str "(data:record :event " event " :check " (pr-str check) " :pass " pass
         " :goals " (column goals) " :authors " (column authors)
         " :versions " (column versions) " :turns " (column turns) ")")))

(defn- outcomes-source [rows]
  (when-not (and (vector? rows) (<= (count rows) 32)
                 (or (empty? rows) (apply < (map :event rows))))
    (throw (ex-info "Expected ordered interaction outcomes" {})))
  (str " :outcomes (data:vector " (apply str (map outcome-source rows)) ")"))

(defn- clock-source [{:keys [elapsed-ms remaining-ms workers] :as clock} roster]
  ;; Only bounded durations for this roster. No request IDs or private
  ;; content enter the isolated world. Role names remain string keys.
  (let [duration? #(and (integer? %) (<= 0 % 9007199254740991))
        fields #{:model-ms :tool-ms :last-model-ms :last-tool-ms}
        timed (:clock-roles roster (:authors roster))]
    (when-not (and (map? clock) (= #{:elapsed-ms :remaining-ms :workers} (set (keys clock)))
                   (duration? elapsed-ms) (duration? remaining-ms)
                   (map? workers) (seq (:authors roster))
                   (= (count timed) (count workers))
                   (every? (set timed) (:authors roster))
                   (= (set (map keyword timed)) (set (keys workers)))
                   (every? #(and (map? %) (every? fields (keys %))
                                 (every? (fn [n] (and (duration? n) (<= n elapsed-ms))) (vals %)))
                           (vals workers)))
      (throw (ex-info "Invalid solve clock" {})))
    (str " :clock (data:record :elapsed-ms " elapsed-ms " :remaining-ms " remaining-ms
         " :workers (data:record"
         (apply str (for [[role times] (sort-by key workers)]
                      (str " " (pr-str (name role)) " (data:record"
                           (apply str (for [[key n] (sort-by key times)] (str " " key " " n))) ")")))
         "))")))

(defn- measurements-source [columns]
  ;; The same literal representation reaches the initial Situation and
  ;; subsequent wakes. Never splice unchecked keys or values into source.
  (when-not (and (map? columns) (<= 1 (count columns) 12)
                 (every? (fn [[k xs]]
                           (and (keyword? k) (nil? (namespace k))
                                (re-matches #"[a-z][a-z0-9-]{0,39}" (name k))
                                (vector? xs) (<= 1 (count xs) 16)
                                (every? #(and (integer? %) (<= 0 % 9007199254740991)) xs)))
                         columns)
                 (apply = (map count (vals columns))))
    (throw (ex-info "Invalid measurement columns" {})))
  (str " :measurements (data:record"
       (apply str (for [[k xs] (sort-by key columns)]
                    (str " " k " (data:vector" (apply str (map #(str " " %) xs)) ")")))
       ")"))

(defn- observation-record [observations]
  ;; Numeric observations can influence a plan but grant no access to the
  ;; running session. Nothing in this record is an effect or a proof receipt.
  (let [facts (dissoc (or observations {}) :timeline :roster :outcomes :clock :measurements)]
    (when-not (and (map? facts) (<= (count (dissoc facts :resume-at)) 24)
                   (or (not (contains? facts :resume-at))
                       (and (integer? (:resume-at facts)) (<= 0 (:resume-at facts) 65535)))
                   (every? (fn [[k v]]
                             (and (keyword? k) (nil? (namespace k))
                                  (re-matches #"[a-z][a-z-]{0,40}" (name k))
                                  (integer? v) (<= 0 v 9007199254740991)))
                           facts))
      (throw (ex-info "Expected bounded numeric observations" {})))
    (str "(data:record" (apply str (for [[k v] (sort-by key facts)] (str " " k " " v)))
         (when (contains? observations :roster) (roster-source (:roster observations)))
         (when (contains? observations :measurements) (measurements-source (:measurements observations)))
         (when (contains? observations :clock) (clock-source (:clock observations) (:roster observations)))
         (when (contains? observations :outcomes) (outcomes-source (:outcomes observations))) ")")))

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

(defn- learned [root claims]
  ;; Only the selected sources and their receipt coordinates leave the
  ;; child. The rest of each claim stays in the lexical continuation.
  (when-not (and (vector? claims) (<= 1 (count claims) 12))
    (throw (ex-info "Expected one to twelve learned claims" {})))
  (let [rows (mapv (fn [{:keys [rule outcome] :as claim}]
                     (assoc (plain (select-keys claim [:goal :role :turn]) 2)
                            :basis (plain (:event outcome) 0)
                            :strategy (retained root rule))) claims)]
    (when (> (count (pr-str rows)) 48000)
      (throw (ex-info "Learned sources exceed the private projection limit" {})))
    rows))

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

(defn- connect-wake [w step reply]
  ;; Declare the application before either argument arrives. The two
  ;; fresh free symbols reserve lexical cells in the child. Keep the
  ;; handler and its captured values connected to their original cells.
  (let [handler (if (= step 1) "on-wake" (str "(data:get strategy:reply-" (dec step) " :then)"))
        rows (str "strategy:rows-" (random-uuid))
        board (str "strategy:board-" (random-uuid))]
    {:waiting (load-text w (str "(define " reply " (" handler " " rows " " board "))"))
     :rows rows :board board}))

(defn- resume-plan [root w step observations & [allow-resample allow-restart connected]]
  ;; Bind only validated observations. The network, lexical bindings and
  ;; child situations remain in this sandbox. Never accept callback code
  ;; from the new observation or flatten the captured network.
  (let [started (System/nanoTime)
        events (:timeline observations)
        input (if (nil? events) "(data:vector)" (event-vector events))
        reply (str "strategy:reply-" step)
        facts (observation-record observations)
        rendered (System/nanoTime)
        {:keys [waiting rows board] :as ports} (or connected (connect-wake w step reply))
        prepared (System/nanoTime)
        ;; Each delivery forks the unsampled application. Build both
        ;; compound inputs in Lain even when the previous ports are reused.
        child (load-text waiting (str "(-> " input " " rows ") (-> " facts " " board ")"))
        extended (System/nanoTime)
        {:keys [status value]} (w/observe child reply)
        observed (System/nanoTime)
        more? (and (map? value) (contains? value :then))
        repeat? (and allow-resample more? (= :resample (:then value)))
        handler-value (when more? (:then value))
        restart? (and allow-restart events (:roster observations)
                      (map? handler-value) (= #{:resume-at} (set (keys handler-value)))
                      (integer? (:resume-at handler-value)) (<= 0 (:resume-at handler-value) 65535)
                      (= [] (:wake value)))]
    (when-not (= :ready status)
      (throw (ex-info (str "Wake " step " is " (name status)
                           ". Check names and inputs in the isolated network.") {})))
    (when-not (and (map? value) (contains? value :plan)
                   (every? #{:plan :wake :retain :inputs :then :margin-ms :basis :carry :screen :trials :learned} (keys value))
                   (or (not (contains? value :learned)) (:roster observations)))
      (throw (ex-info (str "Wake " step " needs a strategy:continue reply.") {})))
    (when (and (contains? value :margin-ms) (not more?))
      (throw (ex-info "A timing margin needs a follow-up network." {})))
    (when (and more? (not (and (contains? value :wake)
                               (or repeat? restart? (app/compiler-callable? handler-value)))))
      (throw (ex-info (str "Wake " step " needs a wake rule and a network for strategy:then.") {})))
    ;; An explicit resample keeps only the unfilled application. A
    ;; transferred continuation may close over either of today's inputs.
    [(if repeat? w child)
     (cond-> (plain (dissoc value :retain :then :learned) 11)
             ;; A timeout with no observations has no comparison to cite.
             (and (nil? events) (= [] (:inputs value))) (dissoc :inputs)
             more? (assoc :continuation true)
             repeat? (assoc :resample true)
             restart? (assoc :restart (:resume-at handler-value))
             (contains? value :learned) (assoc :learned (learned root (:learned value)))
             (contains? value :retain) (assoc :retained (retained root (:retain value))))
     ;; Keep timing out of the callback, cache key and logical replay.
     (when allow-resample
       {:render (- rendered started) :extend (- extended rendered)
        :connect (if connected 0 (- prepared rendered))
        :observe (- observed extended) :project (- (System/nanoTime) observed)})
     (when repeat? ports)]))

(defn- restore-wakes [root w history]
  ;; Only the original request and accepted wake inputs can recreate a
  ;; checkpoint. A terminal reply never supplies a subsequent handler.
  (reduce (fn [parent i]
            (let [[child reply] (resume-plan root parent i (nth history i))]
              (when-not (:continuation reply)
                (throw (ex-info "No further continuation" {})))
              child))
          w (range 1 (count history))))

(defn- evaluate-plan [planner cache {:keys [plan prior observations revision origin timed? allow-resample
                                           allow-restart restore-only]}]
  ;; A worker remembers at most one pure declaration checkpoint. On a
  ;; miss rebuild it from the original observations, never today's board.
  (let [start (System/nanoTime)
        history (cond (nil? origin) [] (map? origin) [origin]
                      (and (vector? origin) (every? map? origin)
                           (or (<= 1 (count origin) 8)
                               ;; Connected teams can observe 24 calls and bounded timer wakes.
                               (and (<= 9 (count origin) 32)
                                    (every? :roster (rest origin))))) origin
                      :else (throw (ex-info "Invalid continuation history" {})))
        _ (when (and restore-only (or (empty? history) revision observations))
            (throw (ex-info "Expected a continuation without a new observation" {})))
        initial (or (first history) observations)
        key [plan prior history]
        cached @cache
        _ (vreset! cache nil)
        hit (and (some? origin) (not revision) (= key (:key cached)))
        events (:timeline initial)
        declaration (when-not hit (if (vector? plan) (program/declaration plan) plan))
        declarations (when-not hit (filter seq? (program/forms declaration)))
        callback? (some #(and (= 'define (first %)) (= 'on-wake (second %))) declarations)
        search? (some #{'(define strategy:search true)} declarations)
        root (if hit (:root cached) (planner events callback? search?))
        prepared (System/nanoTime)
        bound (when-not hit (restore (with-observations root initial) prior))
        installed (System/nanoTime)
        w (if hit (:world cached) (load-text bound declaration))
        ready (if (and origin (not hit))
                (do (when (or revision (not callback?) (not (:continuation (project-plan root w events))))
                      (throw (ex-info "Missing continuation" {})))
                    (restore-wakes root w history))
                w)
        loaded (System/nanoTime)
        [tip result detail ports]
        (cond restore-only [ready {:restored-ns (- loaded start)}]
              origin (resume-plan root ready (count history) observations
                                  (true? allow-resample) (true? allow-restart)
                                  (when hit (:ports cached)))
              revision [w (project-revision root w (:checks observations))]
              :else [w (project-plan root w events)])]
    ;; A restart re-enters the declaration. Its old lexical environment
    ;; cannot stand in for the new base, even on the same evaluator.
    (cond
      restore-only (vreset! cache {:key key :world tip :root root :restored true})
      (and (:continuation result) (not (contains? result :restart)))
      (vreset! cache {:key (if (:resample result) key [plan prior (conj history observations)])
                      :world tip :root root :ports ports}))
    ;; Rebuilding history on a replacement is still a cold decision,
    ;; even if that reconstruction overlapped a pending request.
    (cond-> result
      (and origin (not restore-only)) (assoc :reused (and hit (not (:restored cached))))
      timed? (assoc :phases-ns (merge {:world (- prepared start) :bindings (- installed prepared)
                                       :source (- loaded installed) :result (- (System/nanoTime) loaded)}
                                      detail)))))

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

(defn- planner-library [search?]
  ;; Distinct unsampled scopes keep names like 'answer' and 'finish' free
  ;; for existing authors. No agent-supplied path is resolved here.
  (let [strategies (delay
                     (let [s (if search?
                               (reduce w/library
                                 (w/prepare {} [source/extension @(requiring-resolve 'search.adapter/extension)])
                                 @(requiring-resolve 'search.adapter/libraries))
                               (w/prepare {} [source/extension rows/extension]))]
                       (cond-> (-> [s (session/environment s)]
                                   (library "observatory/strategies.lain")
                                   (library "observatory/contexts.lain"))
                         search? (library "observatory/study.lain"))))
        history (delay (-> @strategies
                           (library "observatory/feedback.lain")
                           (library "observatory/history.lain")))]
    {:strategies strategies :history history}))

(defn -main [& [preload]]
  (let [base (delay (w/prepare))
        normal (planner-library false)
        search (planner-library true)
        cache (volatile! nil)
        planner (fn [events callback? search?]
                  (let [{:keys [history strategies]} (if search? search normal)
                        [s frame] (cond events (with-events @history events)
                                        callback? @history
                                        :else @strategies)]
                    (w/start-in s frame)))]
    ;; Initial startup prepares only an unsampled trusted library. An
    ;; optional reconstruction arrives separately on the private pipe.
    (let [start (System/nanoTime)]
      (println "ready" (case preload
                         "strategies" (do @(:strategies normal) (- (System/nanoTime) start))
                         "history" (do @(:history normal) (- (System/nanoTime) start))
                         0)))
    (flush)
    (doseq [line (line-seq (java.io.BufferedReader. *in*))]
      (let [answer (try (evaluate base planner cache (edn/read-string line))
                        (catch Exception e {:error (subs (str (ex-message e)) 0 (min 240 (count (str (ex-message e)))))}))
            text (pr-str answer)]
        (println (if (< (count text) 65536) text "{:error \"Projection too large\"}"))
        (flush)))))
