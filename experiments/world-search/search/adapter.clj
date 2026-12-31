(ns search.adapter
  "Session bindings for finite data, contradiction observation and tail calls.
   Choice, learning and the continuation to invoke all come from Lain."
  (:require [clojure.set :as set]
            [propagators.cells.value :as value]
            [propagators.compiler-2.language.reader :as reader]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.runtime.session.extension :as ext]
            [propagators.compiler-2.session :as session]
            [propagators.core :as core]
            [propagators.datastructures.layered-value :as datum]
            [propagators.experimental.amb.observation :as obs]
            [propagators.experimental.ttms-application :as ttms-application]
            [propagators.ids :as ids]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.network-builder :as nb]
            [propagators.runner :as runner]
            [propagators.stdlib.premise-publication :as publication]
            [propagators.stdlib.premise-state :as state]
            [search.flow :as flow]
            [search.goals :as goals]
            [search.hypotheses :as hypotheses]
            [search.model :as model]
            [search.tree :as tree]
            [search.proof :as proof]
            [world.program :as program]
            [world.rows :as rows]
            [world.situations :as sit]
            [world.primitives :as world]))

(def ^:dynamic *event* (fn [_ _]))

(defn contradiction-propagator [activate]
  (fn [[source :as inputs] outputs network]
    (let [x (net/network-cell-strongest network source)]
      (if (value/contradiction? (world/base x))
        (activate inputs outputs network)
        []))))

(def conflict-observer
  (let [observe
        (contradiction-propagator
         (fn [[source] [out] n]
           (let [x (net/network-cell-strongest n source)
                 evidence (datum/support-of x)]
             (if (world/current-evidence? n evidence)
               (do (*event* :contradiction evidence)
                   [(message out (publication/content
                                  {:base :conflict :support evidence
                                   :premise-state (state/states-of x)}))])
               []))))]
    (op/propagator-operator
     {:name 'on-contradiction
      :activate (fn [n ins outs _] (observe ins outs n))})))

;; Keep the tail-call argument opaque to compound-object slot discovery.
;; The record is read with data:get and updated by flow:next.
(deftype Step [fields]
  clojure.lang.ILookup
  (valAt [_ k] (get fields k))
  (valAt [_ k absent] (get fields k absent))
  Object
  (equals [_ other] (and (instance? Step other) (= fields (.-fields ^Step other))))
  (hashCode [_] (hash fields)))

(defn- fields [x] (if (instance? Step x) (.-fields ^Step x) x))

;; Use one settled application per reachable unary network. Each invocation
;; adds its argument to that immutable checkpoint. Only the returned data and
;; explicitly selected continuation survive. No trail of invocation graphs.
(defn- application [n callable]
  (when-not (app/compiler-callable? callable)
    (throw (ex-info "Expected a Lain continuation" {:value callable})))
  (let [[ctx f in out] (repeatedly 4 ids/new-node-id)
        prepared (-> n (nb/install-cell ctx :iterate :iterate)
                     (nb/install-cell f callable callable)
                     (nb/ensure-cell in) (nb/ensure-cell out))
        [applied _] (app/install-application
                     {:net prepared :props [] :context-id ctx :application/app-id out}
                     f [in] out)]
    {:network (runner/completed-network (runner/run-network (:props applied) (:net applied)))
     :in in :out out}))

(defn- invoke [{:keys [network in out]} arg]
  (let [[tasks updated] (core/eval-cell in (message in (Step. arg)) network)
        completed (runner/completed-network (runner/run-network tasks updated))
        result (fields (world/base (net/network-cell-strongest completed out)))]
    (when-not (and (map? result) (or (:next result) (contains? result :done)))
      (throw (ex-info "A tail step must return :next or :done"
                      {:result result :step (:gur.flat/name (:next arg))})))
    result))

;; Only explicitly supplied, lexically closed steps can share an installed
;; application across input rounds. Its argument cell is empty. The plan
;; captures neither a prior call's state nor the live receipt network.
(deftype Templates [plans])

(defn- delayed-plans [network fs & [kind]]
  (when-not (and (vector? fs) (every? app/compiler-callable? fs))
    (throw (ex-info (str "Expected a vector of " (or kind "unary Lain networks")) {})))
  (into {} (for [f fs] [f (delay (application network f))])))

;; Only a declared reducer may run at the prepared lexical checkpoint.
;; The plan contains no input. Every element starts from that same plan.
(def ^:private ^:dynamic *reducers* {})

(defn- query-fold [f context initial xs]
  (let [plan (get *reducers* f)]
    (when-not (and plan (vector? xs))
      (throw (ex-info "Expected a declared query reducer and a vector" {})))
    (binding [*reducers* (dissoc *reducers* f)]
      (reduce (fn [acc item]
                (*event* :fold (:compiler-2/declaration-id f))
                (let [{:keys [done] :as result} (invoke @plan {:context context :acc acc :item item})
                      stop (get result :stop false)]
                  (when-not (and (= #{:done} (disj (set (keys result)) :stop)) (boolean? stop))
                    (throw (ex-info "Expected :done with an optional Boolean :stop" {})))
                  (if stop (reduced done) done)))
              initial xs))))

(defn- execute [n input run & [bank]]
  (let [plans (or bank (volatile! {}))]
    (binding [flow/*observe* #(*event* :schedule %)]
      (run (if (:next input) (flow/machine input) input)
           (fn [f {:keys [templates] :as state}]
             (let [frozen (when (instance? Templates templates)
                            (get (.-plans ^Templates templates) f))
                   plan (or (when frozen @frozen) (get @plans f)
                            (get (vswap! plans assoc f (application n f)) f))]
               (*event* (:compiler-2/declaration-id f) state)
               (invoke plan state)))))))

(defn- execution-operator [name run]
  (op/propagator-operator
   {:name name
    :activate (fn [n [in] [out] _]
                (let [state (net/network-cell-strongest n in)]
                  (if (or (value/unusable? state)
                          (not (value/nothing? (net/network-cell-strongest n out))))
                    []
                    [(message out (execute n (world/base state) run))])))}))

;; flow:iterate is single assignment. The connected form can receive a new
;; publication. Preserve the TTMS support of each input on its own result.
(def drain
  (op/propagator-operator
   {:name 'flow:drain
    :activate (fn [n ins [out] ctx]
                (let [p (world/data-operator #(execute n % flow/drive))]
                  ((op/operator-activate p) n ctx ins out)))}))

(def traced-search
  (op/propagator-operator
   {:name 'flow:trace-search
    :activate (fn [n ins [out] ctx]
                (when (value/nothing? (net/network-cell-strongest n out))
                  (let [drive (fn [machine stages]
                                (tree/record-run stages (get-in machine [:ready 0 :state])
                                  (fn [observe]
                                    (let [prior *event*]
                                      (binding [*event* (fn [k state] (prior k state) (observe k state))]
                                        (execute n machine flow/drive))))))]
                    ((op/operator-activate (world/data-operator drive)) n ctx ins out))))}))

(def items
  (op/propagator-operator
   {:name 'data:items
    :activate (fn [n [xs] [out] _]
                (let [{:keys [ready? items]} (obs/list-snapshot n xs)]
                  (if ready?
                    (do (when-not (and (every? world/scalar? items)
                                   (= (count items) (count (distinct items))))
                          (throw (ex-info "Domain elements must be distinct scalars" {})))
                        [(message out items)])
                    [])))}))

(def ^:private search-ops
  {'query:fold query-fold
   'flow:machine flow/machine
   'flow:templates (fn [s fs] (Templates. (delayed-plans (world/network s) fs)))
   'flow:requests flow/requests
   'flow:resume flow/resume
   'situation:join sit/join
   'situation:facts sit/assignments
   'situation:root-id sit/root-id
   'goal:open goals/unresolved
   'proof:conflicts hypotheses/conflicts
   'proof:support proof/checked-support
   'proof:entries proof/entries
   'proof:match proof/applicable
   'proof:backjump proof/backjump
   'proof:coverage proof/coverage
   'ddb:ordered-domain (fn [xs ordered]
                         (when-not (and (vector? ordered) (= (frequencies xs) (frequencies ordered)))
                           (throw (ex-info "A choice strategy must permute the domain" {})))
                         ordered)
   'data:at nth
   'data:merge merge
   'data:peek peek
   'data:pop pop
   'data:set set
   'data:union set/union
   'data:keys #(vec (keys %))
   'data:vals #(vec (vals %))
   'data:has? contains?
   'data:includes? (fn [xs x] (boolean (some #{x} xs)))
   'data:equal? =
   'data:inc inc
   'data:prefix-sums #(vec (reductions + 0 %))
   'data:at-most (fn [xs limit] (filterv #(<= % limit) xs))
   'data:pick (fn [p yes no] (if p yes no))
   'flow:next (fn [s & kvs] (Step. (apply assoc (fields s) kvs)))
   'data:select #(select-keys (fields %1) %2)
   'data:without #(apply dissoc %1 %2)
   'range (fn [lo hi] (vec (range lo (inc hi))))})

(def data-ops (merge search-ops rows/ops))

(def extension
  (ext/extension-bundle
   {:id ::search :effects []
    :bindings (into [['on-contradiction conflict-observer]
                     ['flow:iterate (execution-operator 'flow:iterate flow/drive)]
                     ['flow:step (execution-operator 'flow:step flow/step)]
                     ['ddb:project hypotheses/project-result]
                     ['flow:trace-search traced-search]
                     ['ddb:branch-limit (world/data-operator model/branch-limit)]
                     ['ddb:draw-decisions (world/data-operator tree/drawing)]
                     ['data:items items]]
                    (map (fn [[sym f]] [sym (world/data-operator f)])) data-ops)}))

(def libraries
  ["search/continuations.lain" "search/choice.lain" "search/contradiction.lain" "search/knowledge.lain"
            "search/resolution.lain" "search/ddb.lain"])

(defn prepare
  ([] (prepare {}))
  ([inputs] (reduce world/library (world/prepare inputs [ttms-application/session-extension extension]) libraries)))

(defn- head [form] (when (seq? form) (first form)))
(defn- ref-form [x] (list 'cell:reference x))

(defn- expand-as [text entry]
  (let [[form & more] (reader/source-forms text)
        hypotheses (when (= 'ddb:solve (head form)) (hypotheses/plan form))
        form (or (:form hypotheses) form)
        [_ cells & body] form
        [_ policy & outputs :as call] (last body)
        clauses (butlast body)
        domains (filter #(= 'domain (head %)) clauses)
        names (mapv second domains)
        literal-wire? #(and (= '-> (head %)) (= 3 (count %))
                            (not (symbol? (last %))) (world/scalar? (last %)))
        required? #(or (= 'require (head %)) (literal-wire? %))
        requirements (filter required? clauses)
        ordinary (remove #(or (= 'domain (head %)) (required? %)) clauses)]
    (when-not (and (empty? more) (= 'let-cell (head form)) (= 'solve (head call))
                   (seq domains) (seq outputs) (seq requirements)
                   (every? #(or (literal-wire? %) (= 2 (count %))) requirements)
                   (every? #(= 3 (count %)) domains)
                   (= (count names) (count (distinct names)))
                   (every? (set cells) names) (every? (set names) outputs))
      (throw (ex-info "Expected a finite let-cell question with domains, requirement and solve" {})))
    (let [goals (map (fn [clause]
                       (if (literal-wire? clause)
                         ;; Keep the forward wire. A TTMS observation cannot merge
                         ;; directly into the compiler's plain literal cell.
                         (let [dest (gensym "observed")]
                           (list 'let-cell [dest] (list '-> (second clause) dest)
                                 (list '= dest (last clause))))
                         (second clause))) requirements)
          goal (reduce #(list 'and %1 %2) goals)
          choices (map (fn [[_ name xs]] (list 'domain (ref-form name) (list 'data:items xs)))
                       domains)
          required (list 'require goal)
          test (if hypotheses
                 (list 'data:put required :checks (:checks hypotheses) :names (:names hypotheses))
                 required)
          solve (list entry policy (list 'world:current)
                      (cons 'data:vector choices)
                      test
                      (cons 'data:vector (map ref-form outputs)))]
      (pr-str (list* 'let-cell cells (concat ordinary [solve]))))))

(defn expand
  "Expand the final solve of a finite lexical question into ordinary Lain."
  [text] (expand-as text 'solve))

(defn- model-source? [text]
  (some (some-fn model/solve-call model/requirement?) (reader/source-forms text)))

(defn question [s text]
  (if (model-source? text)
    (:session (model/prepare-question s text))
    (world/source s "question" (expand text))))

(defn run [s]
  (let [v (world/base (world/result (world/start s) "question"))]
    (cond
      (value/nothing? v) {:status :pending :answers []}
      (value/contradiction? v) {:status :error :answers []}
      :else v)))

(defn open-flow
  "Sample source text or ordered [label source] modules returning a flow
   machine. Keep the lexical application network with the cursor."
  [library source]
  (let [[prepared file] (if (vector? source)
                          (program/link library "cursor" source)
                          [(world/source library "cursor" source) "cursor"])
        s (world/start prepared)
        m (world/base (world/result s file))]
    (when-not (and (map? m) (contains? m :ready))
      (throw (ex-info "Expected a flow machine from the program" {})))
    {:network (session/network s) :machine m}))

(defn cursor [library text]
  (assoc (if (model-source? text)
           (model/open-question library text)
           (open-flow library (expand-as text 'search:begin)))
         ::plans []))

(defn step [{:keys [network machine] :as cursor}]
  (let [[root saved :as bank] (::plans cursor)
        plans (volatile! (if (identical? root network) saved {}))
        m (execute network machine flow/step plans)
        result (assoc cursor :machine m)]
    (if (and bank (= :running (:status m)) (<= (count @plans) 16))
      (assoc result ::plans [network @plans])
      (dissoc result ::plans))))

(defn prepare-query
  "Run a finite chain of pure unary networks at one lexical checkpoint.
   Lain chooses the next stage. Only declared entries can be invoked, once
   per query. Declared reducers may repeat over finite vectors. No cursor,
   suspension or input from a previous call survives."
  [{:keys [network machine]} entry]
  (let [state (get-in machine [:ready 0 :state])
        reducers (delayed-plans network (get state :reducers []) "Lain reducers")
        plans (delayed-plans network (filterv app/compiler-callable? (vals state)))]
    (fn [fields]
      (loop [f (get state entry) input fields remaining plans]
        (let [plan (get remaining f)]
          (when-not plan
            (throw (ex-info "Unknown or repeated query stage" {:entry entry})))
          (let [result (binding [*reducers* reducers] (invoke @plan input))]
            (when (:signal result)
              (throw (ex-info "Pure queries cannot suspend or emit signals" {:entry entry})))
            (if (contains? result :done)
              (:done result)
              (recur (:next result) result (dissoc remaining f)))))))))

(defn requests [cursor] (flow/requests (:machine cursor)))
(defn resume [cursor receipt] (update cursor :machine flow/resume receipt))
