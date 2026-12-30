(ns search.hypotheses
  "Lower alternative named closures to finite choice cells and native premise closures."
  (:require [propagators.cells.merge :as merge]
            [propagators.cells.value :as value]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.datastructures.layered-value :as datum]
            [propagators.datastructures.support :as support]
            [propagators.datastructures.support-collection :as collection]
            [propagators.datastructures.tms :as tms]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.stdlib.premise-publication :as publication]
            [propagators.stdlib.premise-state :as state]
            [world.primitives :as world]
            [world.situations :as sit]))

(defn- result-update [network projection choice]
  (when (and (tms/distributed-projection? projection) (datum/layer-present? choice :base))
    (let [raw (tms/distributed-base-value projection)
          label (datum/layer-value choice :base)
          slots (tms/distributed-slots projection)
          fact (get slots (tms/latest-premise-slot-key label))
          premises (into #{} (map tms/support-premise) (tms/distributed-supports projection))
          evidence (datum/support-of choice)]
      ;; A tell assigns a fresh decision port exactly once per situation.
      ;; Check the actual distributed claim against that tell before learning.
      (when (and (= #{label} premises) (tms/active? fact)
                 (= 1 (count evidence))
                 (let [{:keys [source timestamp premises-status] :as entry} (first evidence)]
                   (and (= :active premises-status) (= timestamp (tms/epoch fact))
                        (contains? (net/net-env network) source)
                        (= #{entry} (state/states-of (net/network-cell-strongest network source))))))
        (let [x (if (collection/content? raw) (merge/strongest-value raw network) raw)
              base (if (datum/layer-present? x :base) (datum/layer-value x :base) x)
              supports (support/combine evidence (datum/support-of x))]
          (when-not (value/nothing? base)
            (publication/content {:base base :support supports
                                  :premise-state (support/join supports (state/states-of x))})))))))

(def project-result
  (op/propagator-operator
   {:name 'ddb:project
    :activate (fn [network [in decision] [out] _]
                (when-let [update (result-update network (net/network-cell-strongest network in)
                                                 (net/network-cell-strongest network decision))]
                  [(message out update)]))}))

(defn- definition? [form]
  (and (seq? form) (= 'define (first form))))

(defn- candidate [form]
  (let [[_ name rhs] form
        [ctor params & body] (when (seq? rhs) rhs)]
    (when-not (and (= 3 (count form)) (symbol? name) (seq? ctor) (= 2 (count ctor)) (= 'hypo-net (first ctor))
                   (seq? (second ctor)) (= 'quote (first (second ctor)))
                   (= 2 (count (second ctor))) (symbol? (second (second ctor)))
                   (vector? params) (every? symbol? params)
                   (= (count params) (count (set params))) (not-any? #{'&} params) (seq body))
      (throw (ex-info "Expected (define name ((hypo-net 'premise) [parameters] body ...))" {:form form})))
    {:name name :label (second ctor) :params params :closure (list* 'network params body)}))

(defn- dispatch [name choices selector]
  (let [arity (count (:params (first choices)))
        params (vec (repeatedly arity #(gensym "arg")))
        _ (when-not (every? #(= arity (count (:params %))) choices)
            (throw (ex-info "Hypotheses for one name must have equal arity" {:name name})))
        labels (map :label choices)
        _ (when-not (= (count labels) (count (distinct labels)))
            (throw (ex-info "Premise names must be distinct within a definition" {:name name})))
        branch (fn [{:keys [label closure]}]
                 [(list '= selector label)
                  (list 'ddb:project (list* (list 'premise-closure closure label 1) params) selector)])
        alternatives (map branch choices)]
    (list 'define name
          (list 'network params
                (reduce (fn [tail [condition result]] (list 'if condition result tail))
                        (second (last alternatives)) (reverse (butlast alternatives)))))))

(defn plan [form]
  (let [[_ & body] form
        defs (take-while definition? body)
        clauses (drop (count defs) body)
        candidates (mapv candidate defs)
        names (vec (distinct (map :name candidates)))
        groups (group-by :name candidates)
        selectors (zipmap names (repeatedly #(gensym "choice")))
        [_ policy & outputs :as solve] (last clauses)]
    (when-not (and (seq defs) (= 'solve (first solve)) (seq outputs)
                   (every? selectors outputs) (seq (butlast clauses))
                   (every? #(and (seq? %) (= 'require (first %)) (= 2 (count %))) (butlast clauses)))
      (throw (ex-info "Expected hypotheses, at least one requirement, then (solve ddb name ...)" {})))
    (let [checks
          (mapv (fn [[_ expr]]
                  (let [comparison? (and (seq? expr) (#{'= '< '> '<= '>=} (first expr))
                                         (= 3 (count expr)))
                        operands (when comparison? (mapv (fn [_] (gensym "operand")) (rest expr)))
                        id (gensym "requirement")]
                    {:definitions (concat (map #(list 'define %1 %2) operands (when comparison? (rest expr)))
                                          [(list 'define id (if comparison? (cons (first expr) operands) expr))])
                     :goal id
                     :refs (list 'data:record :expression (pr-str expr) :cell (list 'cell:reference id)
                                 :operands (cons 'data:vector (map #(list 'cell:reference %) operands)))}))
                (butlast clauses))]
      {:form (list* 'let-cell (mapv selectors names)
                    (concat (for [name names] (list 'domain (selectors name) (cons 'list (map :label (groups name)))))
                            (for [name names] (dispatch name (groups name) (selectors name)))
                            (mapcat :definitions checks)
                            (map #(list 'require (:goal %)) checks)
                            [(list* 'solve policy (map selectors outputs))]))
       :checks (cons 'data:vector (map :refs checks))
       :names (cons 'data:record
                    (mapcat (fn [name] [(list 'cell:reference (selectors name)) (list 'quote name)]) names))})))

(defn conflicts [s {:keys [checks names]}]
  (let [observe #(world/observe (:world s) %)
        assignment (sit/assignments s)]
    (into []
          (keep (fn [{:keys [cell expression operands]}]
                  (let [o (observe cell)]
                    (when (sit/failure? s o)
                      {:requirement expression :result (:value o)
                       :operands (mapv (comp :value observe) operands)
                       :premises (into (sorted-map) (for [{:keys [source]} (:evidence o)
                                               :when (contains? names source)]
                                           [(names source) (assignment source)]))}))))
          checks)))
