(ns search.model
  "Build a finite DDB network before supplying its hypothetical implementations."
  (:require [clojure.string :as str]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.session :as session]
            [propagators.ids :as ids]
            [search.hypotheses :as hypo]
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
        checks (for [n goals]
                 (list 'data:record :expression (pr-str (definitions n)) :cell (reference n)
                       :operands (vector-form (map reference (get (:comparisons model) n)))))
        names (cons 'data:record (mapcat #(vector (reference (selectors %)) (list 'quote %)) choices))
        test (cond-> (list 'data:put (list 'require goal) :checks (vector-form checks) :names names)
               (next goals) (concat [:requirements (vector-form (map #(list 'require %) (next goals)))])
               (seq budgets) (concat [:max-branches (list 'ddb:branch-limit (first budgets))]))
        domains (for [n choices] (list 'domain (reference (selectors n)) (list 'data:items (options n))))
        solve (list 'solve-traced 'ddb (list 'world:current) (vector-form domains) test
                    (vector-form (map (comp reference selectors) choices)))]
    (when-not goal (throw (ex-info "Expected a Boolean definition cell from this model" {})))
    (let [model (install model "question" [(list 'define raw solve) raw])]
      (install model "model-result" [(or result-name (list 'ddb:report raw))]))))

(defn attach
  "Attach the situation solver to an existing model cell before supplying closures."
  [model goal-id] (attach-to model goal-id nil (gensym "solver-result") []))

(defn solve-call [form]
  (let [rhs (if (= 'define (head form)) (nth form 2 nil) form)]
    (when (and (= 'ddb:solve (head rhs)) (<= 2 (count rhs) 3) (symbol? (second rhs))) rhs)))

(defn requirement? [form] (= 'require (head form)))

(defn- normalize-question [forms]
  (let [requirements (filterv requirement? forms)]
    (if (empty? requirements)
      [forms nil]
      (do
        (when (or (some solve-call forms) (some #(not= 2 (count %)) requirements))
          (throw (ex-info "Use one predicate per require and omit explicit ddb:solve" {})))
        (let [goals (mapv (fn [_] (gensym "requirement")) requirements)
              predicates (map #(list 'define %1 (second %2)) goals requirements)]
          [(concat (remove requirement? forms) predicates [(list 'ddb:solve (first goals))]) goals])))))

(defn prepare-question
  "Compile declarations, one goal-cell solve and any ordinary consumers of its named result."
  [library source]
  (let [[forms required] (normalize-question (program/forms source))
        [declarations [form & consumers]] (split-with (complement solve-call) forms)
        goal (second (solve-call form))
        named? (= 'define (head form))
        report (when named? (second form))]
    (when-not (and goal (or (not named?) (and (symbol? report) (= 3 (count form))))
                   (or report (empty? consumers)) (not-any? solve-call consumers))
      (throw (ex-info "Expected one (ddb:solve goal-cell); bind the report to use it in later forms" {})))
    (let [raw (gensym "solver-result")
          forms (if report (cons (list 'define report (list 'ddb:report raw)) declarations) declarations)
          body (text forms)
          declared (assoc (declare-model library body raw) :required required)
          bodies (implementations body)
          build (fn [budgets]
                  (let [attached (attach-to declared (get (:ports declared) goal) report raw budgets)
                        wired (cond-> attached (seq consumers) (install "projection" consumers))]
                    (:session (reduce supply wired bodies))))]
      {:goal goal :output (if (seq consumers) "projection" "model-result")
       :session (build (drop 2 (solve-call form)))
       :with-branch-limit (fn [n] (build [(branch-limit n)]))})))
