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
  [library source]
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
        names (concat (map second defs) (map second domains) (keys groups))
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

(defn- attach-to [{:keys [ports choices selectors options definitions] :as model} goal-id result-name]
  (let [goal (some (fn [[n _]] (when (= goal-id (ports n)) n)) definitions)
        expr (definitions goal)
        observed (get (:comparisons model) goal)
        checks (list 'data:record :expression (pr-str expr) :cell (reference goal)
                     :operands (vector-form (map reference observed)))
        names (cons 'data:record (mapcat #(vector (reference (selectors %)) (list 'quote %)) choices))
        test (list 'data:put (list 'require goal) :checks (vector-form [checks]) :names names)
        domains (for [n choices] (list 'domain (reference (selectors n)) (list 'data:items (options n))))
        solve (list 'solve-traced 'ddb (list 'world:current) (vector-form domains) test
                    (vector-form (map (comp reference selectors) choices)))]
    (when-not goal (throw (ex-info "Expected a Boolean definition cell from this model" {})))
    (install model "question" (if result-name [(list 'define result-name solve) result-name] [solve]))))

(defn attach
  "Attach the situation solver to an existing model cell before supplying closures."
  [model goal-id] (attach-to model goal-id nil))

(defn solve-call [form]
  (let [rhs (if (= 'define (head form)) (nth form 2 nil) form)]
    (when (and (= 'ddb:solve (head rhs)) (= 2 (count rhs)) (symbol? (second rhs))) rhs)))

(defn prepare-question
  "Compile declarations, one goal-cell solve and any ordinary consumers of its named result."
  [library source]
  (let [[declarations [form & consumers]] (split-with (complement solve-call) (program/forms source))
        goal (second (solve-call form))
        named? (= 'define (head form))
        report (when named? (second form))]
    (when-not (and goal (or (not named?) (and (symbol? report) (= 3 (count form))))
                   (or report (empty? consumers)) (not-any? solve-call consumers))
      (throw (ex-info "Expected one (ddb:solve goal-cell); bind the report to use it in later forms" {})))
    (let [body (text declarations)
          declared (declare-model library body)
          _ (when (contains? (:ports declared) report)
              (throw (ex-info "Report name is already defined" {:name report})))
          attached (attach-to declared (get (:ports declared) goal) report)
          wired (cond-> attached (seq consumers) (install "projection" consumers))]
      {:goal goal :output (if (seq consumers) "projection" "question")
       :session (:session (reduce supply wired (implementations body)))})))
