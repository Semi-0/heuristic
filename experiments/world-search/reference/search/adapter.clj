(ns search.adapter
  "Session bindings for finite data, contradiction observation and tail calls.
   Choice, learning and the continuation to invoke all come from Lain."
  (:require [clojure.set :as set]
            [propagators.cells.value :as value]
            [propagators.compiler-2.language.reader :as reader]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.runtime.session.extension :as ext]
            [propagators.core :as core]
            [propagators.datastructures.layered-value :as datum]
            [propagators.experimental.amb.observation :as obs]
            [propagators.ids :as ids]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.network-builder :as nb]
            [propagators.runner :as runner]
            [propagators.stdlib.premise-publication :as publication]
            [propagators.stdlib.premise-state :as state]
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

(defn- iterate-network [n initial]
  (loop [state initial plans {}]
    (if (contains? state :done)
      (:done state)
      (let [f (:next state)
            plan (or (get plans f) (application n f))]
        (*event* (:compiler-2/declaration-id f) state)
        (recur (invoke plan state) (assoc plans f plan))))))

(def iterate-operator
  (op/propagator-operator
   {:name 'flow:iterate
    :activate (fn [n [in] [out] _]
                (let [state (net/network-cell-strongest n in)]
                  (if (or (value/unusable? state)
                          (not (value/nothing? (net/network-cell-strongest n out))))
                    []
                    [(message out (iterate-network n (world/base state)))])))}))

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

(defn- submap? [a b]
  (every? (fn [[k v]] (and (contains? b k) (= v (get b k)))) a))

(def data-ops
  {'data:put assoc
   'data:matches? submap?
   'data:merge merge
   'data:peek peek
   'data:pop pop
   'data:distinct #(vec (distinct %))
   'data:set set
   'data:union set/union
   'data:keys #(vec (keys %))
   'data:vals #(vec (vals %))
   'data:has? contains?
   'data:count count
   'data:equal? =
   'data:inc inc
   'data:pick (fn [p yes no] (if p yes no))
   'data:index (fn [xs k] (into {} (map (juxt k identity)) xs))
   'data:values (fn [m ks] (mapv m ks))
   'flow:next (fn [s & kvs] (Step. (apply assoc (fields s) kvs)))
   'data:select #(select-keys (fields %1) %2)
   'data:without #(apply dissoc %1 %2)
   'data:submaps (fn [xs row] (filterv #(submap? % row) xs))
   'data:supersets (fn [xs row] (filterv #(submap? row %) xs))
   'range (fn [lo hi] (vec (range lo (inc hi))))})

(def extension
  (ext/extension-bundle
   {:id ::search :effects []
    :bindings (into [['on-contradiction conflict-observer]
                     ['flow:iterate iterate-operator]
                     ['data:items items]]
                    (map (fn [[sym f]] [sym (world/data-operator f)])) data-ops)}))

(defn prepare
  ([] (prepare {}))
  ([inputs]
   (reduce world/library (world/prepare inputs [extension])
           ["search/choice.lain" "search/contradiction.lain" "search/knowledge.lain"
            "search/resolution.lain" "search/ddb.lain"])))

(defn- head [form] (when (seq? form) (first form)))
(defn- ref-form [x] (list 'cell:reference x))

(defn expand
  "Read one lexical question. Only the final solve owns these declarations.
   The compiler receives ordinary Lain, including all predicate expressions."
  [text]
  (let [[form & more] (reader/source-forms text)
        [_ cells & body] form
        [_ policy & outputs :as call] (last body)
        clauses (butlast body)
        domains (filter #(= 'domain (head %)) clauses)
        names (mapv second domains)
        literal-wire? #(and (= '-> (head %)) (= 3 (count %))
                            (world/scalar? (last %)))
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
          solve (list 'solve policy (list 'world:current)
                      (cons 'data:vector choices)
                      (list 'require goal)
                      (cons 'data:vector (map ref-form outputs)))]
      (pr-str (list* 'let-cell cells (concat ordinary [solve]))))))

(defn question [s text] (world/source s "question" (expand text)))
(defn run [s]
  (let [v (world/base (world/result (world/start s) "question"))]
    (cond
      (value/nothing? v) {:status :pending :answers []}
      (value/contradiction? v) {:status :error :answers []}
      :else v)))
