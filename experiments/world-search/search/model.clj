(ns search.model
  "Build a finite DDB network before supplying its hypothetical implementations."
  (:require [clojure.string :as str]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.session :as session]
            [propagators.ids :as ids]
            [search.hypotheses :as hypo]
            [world.primitives :as world]
            [world.program :as program]))

(defn- head [x] (when (seq? x) (first x)))
(defn- reference [x] (list 'cell:reference x))
(defn- vector-form [xs] (cons 'data:vector xs))
(defn- text [forms] (str/join "\n" (map pr-str forms)))

(defn- install [model file forms]
  (update model :session session/extend-session
          (session/session-extension {:id file :target (:frame model)
                                      :files {file (text forms)}})))

(defn- hypothesis? [form]
  (and (= 'define (head form)) (= 'hypo-net (head (head (nth form 2 nil))))))

(defn implementations [source]
  (filterv hypothesis? (program/forms source)))

(defn- comparison-operands [expr]
  (when (and (seq? expr) (#{'= '< '> '<= '>=} (first expr)) (= 3 (count expr)))
    (mapv (fn [x] (if (symbol? x) x (gensym "operand"))) (rest expr))))

(defn- declare-choices [library source reserved open]
  (let [forms (program/forms source)
        _ (when-not (every? #(and (seq? %) (= 3 (count %)) (symbol? (second %))
                                  (#{'define 'domain} (first %))) forms)
            (throw (ex-info "Expected a model of top-level definitions and domains" {})))
        candidates (mapv hypo/candidate (filter hypothesis? forms))
        groups (group-by :name candidates)
        ordinary (remove hypothesis? forms)
        domains (filter #(= 'domain (head %)) ordinary)
        defs (filter #(= 'define (head %)) ordinary)
        choices (into (vec open) (distinct (map second (filter #(or (hypothesis? %) (= 'domain (head %))) forms))))
        inputs (zipmap open (repeatedly #(gensym "labels")))
        names (concat open (vals inputs) (map second defs) (map second domains) (keys groups) reserved)
        selectors (into {} (map (fn [n] [n (if (or (inputs n) (groups n)) (gensym "choice") n)]) choices))
        bodies (into {} (for [{:keys [name label]} candidates] [[name (second label)] (gensym "implementation")]))
        comparisons (into {} (for [[_ n expr] defs :let [refs (comparison-operands expr)] :when refs] [n refs]))
        observed-defs (mapcat (fn [[_ n expr :as form]]
                                (if-let [refs (comparisons n)]
                                  (concat (for [[ref arg] (map vector refs (rest expr)) :when (not= ref arg)]
                                            (list 'define ref arg))
                                          [(list 'define n (cons (first expr) refs))])
                                  [form])) defs)
        frame (ids/new-node-id)
        aliases (into {} (for [n (distinct (concat names (vals bodies) (vals selectors)))]
                           [n (ids/new-node-id)]))
        options (merge inputs (into {} (for [[_ n xs] domains] [n xs]))
                       (into {} (for [[n cs] groups] [n (cons 'list (map :label cs))])))
        model {:frame frame :ports aliases :choices choices :selectors selectors :options options
               :bodies bodies :comparisons comparisons
               :arities (into {} (for [{:keys [name params]} candidates] [name (count params)]))
               :definitions (into {} (map (juxt second #(nth % 2)) defs))}]
    (when-not (and (seq choices) (= (count names) (count (distinct names))))
      (throw (ex-info "Expected distinct definitions and finite choices" {})))
    (let [s (session/extend-session library
              (session/session-extension {:id frame :frames {frame {:parent (session/environment library)
                :bindings (mapv (fn [[n id]] [n (env/cell-binding id)]) aliases)}}}))
          dispatches (for [[n cs] groups]
                       (hypo/dispatch n (for [c cs] (assoc c :closure (bodies [n (second (:label c))]))) (selectors n)))]
      (cond-> (assoc model :session s)
        (seq (concat dispatches observed-defs)) (install "model.lain" (concat dispatches observed-defs))))))

(defn declare-model
  "Reserve choice and implementation cells before supplying the candidate bodies."
  [library source & reserved] (declare-choices library source reserved nil))

(defn supply
  "Feed one original hypothetical definition into its reserved cell, once."
  [model form]
  (let [{:keys [name label closure params]} (hypo/candidate form)
        k [name (second label)] port (get (:bodies model) k)]
    (when-not (and port (not (contains? (:supplied model) k))
                   (= (count params) (get (:arities model) name)))
      (throw (ex-info "Unknown or already supplied hypothetical definition" {:choice k})))
    (-> model (install (str port ".lain") [(list '-> closure port)]) (update :supplied (fnil conj #{}) k))))

(defn branch-limit [n]
  (when-not (and (integer? n) (<= 0 n))
    (throw (ex-info "DDB branch limit must be a nonnegative integer" {:limit n})))
  n)

(defn- attach-to [{:keys [ports choices selectors options definitions] :as model} goal-id result-name raw budgets]
  (let [goal (some (fn [[n _]] (when (= goal-id (ports n)) n)) definitions)
        goals (or (:required model) [goal])
        links (:links model)
        watch (fn [n]
                (if (get links n)
                  (list 'data:record :wire true :goal (reference n)
                        :event (reference (list 'on-contradiction n)))
                  (list 'require n)))
        checks (for [n goals]
                 (list 'data:record :expression (pr-str (or (:form (get links n)) (definitions n)))
                       :wire (contains? links n) :cell (reference n)
                       :operands (vector-form (map reference (get (:comparisons model) n)))))
        names (cons 'data:record (mapcat #(vector (reference (selectors %)) (list 'quote %)) choices))
        test (cond-> (list 'data:put (watch goal) :checks (vector-form checks) :names names)
               (or (:first? model) (seq (:strategies model))) (concat [:first-answer true])
               (:open-flag model) (concat [:open (:open-flag model)])
               (and (:open model) (:first? model)) (concat [:feedback true])
               (next goals) (concat [:requirements (vector-form (map watch (next goals)))])
               (seq budgets) (concat [:max-branches (list 'ddb:branch-limit (first budgets))]))
        domains (for [n choices
                      :let [ref (reference (selectors n)) xs (list 'data:items (options n))]]
                  (if-let [strategy (get (:strategies model) n)]
                    (list 'choose ref xs strategy)
                    (list 'domain ref xs)))
        solve (list (if (:cursor? model) 'search:begin 'solve-traced) 'ddb (list 'world:current) (vector-form domains) test
                    (vector-form (map (comp reference selectors) choices)))]
    (when-not goal (throw (ex-info "Expected a Boolean definition cell from this model" {})))
    (let [model (install model "question" [(list 'define raw solve) raw])]
      (if (:cursor? model) model
        (install model "model-result" [(or result-name (list 'ddb:report raw))])))))

(defn attach
  "Attach the situation solver to an existing model cell before supplying closures."
  [model goal-id] (attach-to model goal-id nil (gensym "solver-result") []))

(defn solve-call [form]
  (let [rhs (if (= 'define (head form)) (nth form 2 nil) form)]
    (when (and (#{'ddb:solve 'ddb:solve-all} (head rhs)) (<= 2 (count rhs) 3) (symbol? (second rhs))) rhs)))

(defn requirement? [form] (contains? #{'require '<->} (head form)))

(defn- constraint [form]
  (case (head form)
    require (do
              (when-not (= 2 (count form))
                (throw (ex-info "Expected one predicate per require" {})))
              {:goal (gensym "requirement") :expr (second form)})
    <-> (let [[_ lhs rhs] form
              literal? #(and (not (symbol? %)) (world/scalar? %))
              [expr x] (if (literal? lhs) [rhs lhs] [lhs rhs])]
          (when-not (and (= 3 (count form)) (literal? x) (or (symbol? expr) (seq? expr)))
            (throw (ex-info "Expected (<-> expression scalar) or its reverse" {:form form})))
          {:goal (if (symbol? expr) expr (gensym "endpoint"))
           :expr expr :fact (gensym "fact") :value x :form form})))

(defn- normalize-question [forms]
  (let [choosers (filter #(= 'choose (head %)) forms)
        strategies (into {} (map (fn [[_ n f :as form]]
                                   (when-not (and (symbol? n) (<= 2 (count form) 3))
                                     (throw (ex-info "Expected (choose name [strategy])" {})))
                                   [n (if (= 2 (count form)) 'order-choices f)]) choosers))
        forms (remove #(= 'choose (head %)) forms)
        domains (set (map second (filter #(= 'domain (head %)) forms)))
        ;; A fixed fact must never prefill the fresh tell port. Observe a
        ;; downstream copy of a directly constrained domain instead.
        checks (mapv (fn [form]
                       (let [c (constraint form)]
                         (if (domains (:goal c)) (assoc c :goal (gensym "endpoint")) c)))
                     (filter requirement? forms))
        explicit (some solve-call forms)
        selected (second explicit)
        endpoint (some #(when (and (:fact %) (= selected (:expr %))) (:goal %)) checks)
        goals (mapv :goal checks)
        endpoints (map #(if (and (:fact %) (symbol? (:expr %))) (:expr %) (:goal %)) checks)
        links (into {} (for [c checks :when (:fact c)] [(:goal c) c]))]
    (when (or (not= (count strategies) (count choosers))
              (not= (count goals) (count (distinct endpoints))))
      (throw (ex-info "Use one chooser per input and one constraint per endpoint" {})))
    (when (and explicit (seq checks) (not endpoint))
      (throw (ex-info "Solve a named endpoint of a declared <-> constraint" {})))
    (let [[decl tail] (split-with (complement solve-call) forms)]
      (when (some requirement? tail)
        (throw (ex-info "Declare constraints before solving their endpoint" {})))
      ;; Reserve the finite labels in source order. The closures themselves
      ;; are supplied only after the constraints and solver are attached.
      {:forms (concat (remove requirement? decl) (filter hypothesis? tail)
                      (for [{:keys [goal expr]} checks :when (not= goal expr)] (list 'define goal expr))
                      (if explicit (remove hypothesis? tail) (when (seq goals) [(list 'ddb:solve (first goals))])))
       :endpoint endpoint :strategies strategies :links links
       :first? (and endpoint (= 'ddb:solve (head explicit)))
       :required (if endpoint (into [endpoint] (remove #{endpoint} goals)) (not-empty goals))})))

(defn- wire-model [library body raw {:keys [strategies links] :as plan}]
  (let [model (declare-choices library body
                               (concat [raw] (map :fact (vals links)) (:reserved plan))
                               (:open plan))
        ports (:ports model)]
    (when-not (and (every? (:selectors model) (keys strategies))
                   (every? #(contains? (:definitions model) %) (keys links)))
      (throw (ex-info "Expected a declared choice and defined wire endpoints" {})))
    (cond-> (merge model (dissoc plan :forms))
      (seq links)
      (update :session world/merge-facts
              (into {} (for [{:keys [fact value]} (vals links)] [(ports fact) value])))
      (seq links)
      (install "constraints" (for [[goal {:keys [fact]}] links] (list '<-> goal fact))))))

(defn- prepare-model [library source cursor?]
  (let [{:keys [forms] :as plan} (normalize-question (program/forms source))
        [declarations [form & consumers]] (split-with (complement solve-call) forms)
        goal (or (:endpoint plan) (second (solve-call form)))
        named? (= 'define (head form))
        report (when named? (second form))]
    (when-not (and goal (or (not named?) (and (symbol? report) (= 3 (count form))))
                   (or report (empty? consumers)) (not-any? solve-call consumers))
      (throw (ex-info "Expected one (ddb:solve goal-cell); bind the report to use it in later forms" {})))
    (when (and cursor? (seq consumers))
      (throw (ex-info "Use a model session for report consumers" {})))
    (let [raw (gensym "solver-result")
          forms (if (and report (not cursor?)) (cons (list 'define report (list 'ddb:report raw)) declarations) declarations)
          body (text forms)
          declared (wire-model library body raw (assoc plan :cursor? cursor?))
          bodies (implementations body)
          build (fn [budgets]
                  (let [attached (attach-to declared (get (:ports declared) goal) report raw budgets)
                        wired (cond-> attached (seq consumers) (install "projection" consumers))]
                    (:session (reduce supply wired bodies))))]
      (let [prepared (build (drop 2 (solve-call form)))]
        (if cursor?
          {:session prepared
           :description {:goal goal :implementations bodies :definitions (:definitions declared)
                         :goal-id (get-in declared [:ports goal])
                         :fact-id (get (:ports declared) (get-in plan [:links goal :fact]))}}
          {:goal goal :output (if (seq consumers) "projection" "model-result")
           :session prepared :with-branch-limit (fn [n] (build [(branch-limit n)]))})))))

(defn prepare-question
  "Compile a model with wire constraints, predicates or an explicit goal-cell solve."
  [library source] (prepare-model library source false))

(defn- start-cursor [started description]
  {:network (session/network started)
   :machine (world/base (world/result started "question"))
   :model description})

(defn open-question
  "Start at the same wired checkpoint, before the first choice is made."
  [library source]
  (let [{:keys [session description]} (prepare-model library source true)]
    (start-cursor (world/start session) description)))

(defn- live-inputs [library declarations explicit]
  ;; Visit direct arguments before the call head. Local scopes can bind
  ;; the same names, so leave their bodies to the compiler.
  (let [defined (set (map second declarations))
        choices (volatile! [])
        known? #(or (defined %)
                    (env/resolve-binding-id (session/network library)
                                            (session/environment library) %))]
    (letfn [(choice [n]
              (vswap! choices conj n)
              n)
            (visit [expr]
              (if-not (seq? expr) expr
                (let [[op & args] expr]
                  (case op
                    (quote network let let-cell) expr
                    ddb:choice
                    (let [[n] args]
                      (when-not (and (= 1 (count args)) (symbol? n)
                                     (if explicit (some #{n} explicit) (not (known? n))))
                        (throw (ex-info "Expected (ddb:choice family) for an open input" {:form expr})))
                      (choice n))
                    cond (if (and (= 1 (count args)) (vector? (first args)))
                           (list op (mapv visit (first args))) expr)
                    (let [inputs (mapv visit args)]
                      (when (and (not explicit) (symbol? op)
                                 (not (#{'if 'when} op)) (not (known? op)))
                        (choice op))
                      (cons (visit op) inputs))))))]
      (let [forms (mapv (fn [[_ n expr]] (list 'define n (visit expr))) declarations)]
        [forms (or explicit (vec (distinct @choices)))]))))

(defn watch
  "Wire a model and its Lain solver before any candidate labels exist."
  [library source]
  (let [source-forms (program/forms source)
        explicit? (= 'ddb:open (head (first source-forms)))
        body (if explicit? (rest source-forms) source-forms)
        {:keys [forms endpoint] :as plan} (normalize-question body)
        solve (last forms)
        named? (= 'define (head solve))
        report (when named? (second solve))
        flag (gensym "open") receipt (gensym "receipt") raw (gensym "solver-result")]
    (when-not (and endpoint (empty? (:strategies plan)) (= (rest (solve-call solve)) [endpoint])
                   (or (not named?) (and (symbol? report) (= 3 (count solve))))
                   (every? #(and (= 'define (head %)) (= 3 (count %)) (not (hypothesis? %))
                                 (not (solve-call %))) (butlast forms)))
      (throw (ex-info "Call a hypothesis family, constrain the result and solve at that endpoint" {})))
    (let [[declarations names] (live-inputs library (butlast forms)
                                            (when explicit? (rest (first source-forms))))
          _ (when-not (and (seq names) (every? symbol? names))
              (throw (ex-info "Call a family directly or pass (ddb:choice family) as an argument" {})))
          plan (assoc plan :open names :cursor? true :open-flag flag
                      :receipt receipt :report report
                      :reserved (cond-> [flag receipt] report (conj report)))
          m (wire-model library (text declarations) raw plan)]
      (cond-> (attach-to m (get-in m [:ports endpoint]) nil raw [])
        report (install "report" [(list 'define report (list 'ddb:report receipt))])))))

(defn offer
  "Extend the same unsampled session with one conditional publication."
  [m form]
  (let [{:keys [name label params closure]} (hypo/candidate form)
        key [name (second label)] selector (get-in m [:selectors name])]
    (when-not (and selector (not (:closed m)) (not (contains? (:supplied m) key))
                   (= (count params) (get-in m [:arities name] (count params))))
      (throw (ex-info "Expected a new label of the same arity in an open family" {:choice key})))
    (-> m
        (install (str (gensym "candidate") ".lain")
                 [(list '-> (list 'ttms-premise-closure
                                  (list 'switch closure (list '= selector label)) selector) name)])
        (update :supplied (fnil conj #{}) key)
        (update :implementations (fnil conj []) form)
        (update-in [:labels name] (fnil conj []) label)
        (assoc-in [:arities name] (count params)))))

(defn close [m endpoint]
  (when (or (:closed m) (not= endpoint (:endpoint m)))
    (throw (ex-info "Close the open result cell once" {})))
  (assoc m :closed true))

(defn snapshot [{:keys [options labels choices endpoint ports links definitions implementations] :as m}]
  (let [domains (for [n choices] (list '-> (cons 'list (get labels n)) (options n)))
        s (install m "domains" (cons (list '-> (not (:closed m)) (:open-flag m)) domains))
        started (world/start (:session s))]
    (assoc (start-cursor started {:goal endpoint :definitions definitions :implementations implementations
                                 :goal-id (ports endpoint) :fact-id (ports (get-in links [endpoint :fact]))})
           :sample started
           ;; Describe revision identity and observations without retaining the
           ;; unsampled session or changing any of the solver's domain cells.
           :revision (select-keys m [:frame :choices :report :listener :closed]))))

(defn listen [{:keys [receipt first?] :as m} form]
  (when-not (and (= 'console:out (head form)) (= 2 (count form)) (not (:closed m))
                 (or first? (and (:report m) (not= (:endpoint m) (second form)))))
    (throw (ex-info "Expected a console:out subscription before closing" {})))
  ;; Even the observed value is available at the root. Do not send an
  ;; effect while the solver is exploring an uncommitted child.
  (let [gate (if first?
               (list 'if (list 'data:equal? (list 'data:get receipt :status) :satisfied) form false)
               (list 'when receipt form))]
    (-> m (install (str (gensym "listener")) [gate]) (update :listener (fnil conj []) form))))

(defn publish [m cursor result]
  (let [target (if-let [w (:witness result)] (world/checkpoint w) (:sample cursor))
        input (session/cell-input (get-in m [:ports (:receipt m)]) (dissoc result :witness))]
    (session/advance target [input])))
