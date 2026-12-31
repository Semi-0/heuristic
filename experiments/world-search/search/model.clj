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

(defn declare-model
  "Reserve choice and implementation cells, and compile ordinary definitions.
   Candidate bodies remain separate publications until supply is called."
  [library source & reserved]
  (let [forms (program/forms source)
        _ (when-not (every? #(and (seq? %) (= 3 (count %)) (symbol? (second %))
                                  (#{'define 'domain} (first %))) forms)
            (throw (ex-info "Expected a model of top-level definitions and domains" {})))
        candidates (mapv hypo/candidate (filter hypothesis? forms))
        groups (group-by :name candidates)
        ordinary (remove hypothesis? forms)
        domains (filter #(= 'domain (head %)) ordinary)
        defs (filter #(= 'define (head %)) ordinary)
        choices (vec (distinct (map second (filter #(or (hypothesis? %) (= 'domain (head %))) forms))))
        names (concat (map second defs) (map second domains) (keys groups) reserved)
        selectors (into {} (map (fn [n] [n (if (groups n) (gensym "choice") n)]) choices))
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
        options (merge (into {} (for [[_ n xs] domains] [n xs]))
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
               (seq (:strategies model)) (concat [:first-answer true])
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
    (when (and (= 'ddb:solve (head rhs)) (<= 2 (count rhs) 3) (symbol? (second rhs))) rhs)))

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
       :required (if endpoint (into [endpoint] (remove #{endpoint} goals)) (not-empty goals))})))

(defn- wire-model [library body raw {:keys [strategies links] :as plan}]
  (let [model (apply declare-model library body raw (map :fact (vals links)))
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

(defn open-question
  "Start at the same wired checkpoint, before the first choice is made."
  [library source]
  (let [{:keys [session description]} (prepare-model library source true)
        started (world/start session)]
    {:network (session/network started)
     :machine (world/base (world/result started "question"))
     :model description}))
