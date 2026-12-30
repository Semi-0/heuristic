(ns world.primitives
  "Opt-in, pure compiler-2 checkpoints. A root is sampled after declaration
   quiescence, before any consumer of world:current runs."
  (:refer-clojure :exclude [extend])
  (:require [clojure.java.io :as io]
            [world.program :as program]
            [propagators.cells.cell :as cell]
            [propagators.cells.merge :as merge]
            [propagators.cells.value :as value]
            [propagators.compiler-2.compiler.basis :as basis]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.model.operator-value :as op]
            [propagators.compiler-2.runtime.one-time-network :as once]
            [propagators.compiler-2.runtime.operators.network-observation :as topology]
            [propagators.compiler-2.runtime.session.extension :as ext]
            [propagators.compiler-2.session :as session]
            [propagators.datastructures.layered-value :as datum]
            [propagators.datastructures.support :as support]
            [propagators.experimental.ttms-primitives :as ttms]
            [propagators.experimental.ttms-publication :as stamp]
            [propagators.ids :as ids]
            [propagators.message :refer [message]]
            [propagators.network :as net]
            [propagators.network-builder :as nb]
            [propagators.stdlib.premise-publication :as publication]
            [propagators.stdlib.premise-state :as state]))

;; Opaque to the layer algebra, and cheap to hash even for deep histories.
(deftype World [checkpoint frame history])
(defn checkpoint [^World w] (.-checkpoint w))
(defn network [w] (session/network (checkpoint w)))
(defn lineage [w] (if (instance? World w) (.-history ^World w) w))

(defn- at-frame [s frame]
  (World. s frame {:id (random-uuid) :action :initial :parent :none}))

(defn current [s] (at-frame s (session/environment s)))

(defn base [x]
  (if (datum/layer-present? x :base) (datum/layer-value x :base) x))

(defn- lookup-cell [^World w target]
  (let [n (network w)
        id (if (or (string? target) (symbol? target))
             (env/lexical-binding-id n (symbol target) (.-frame w))
             target)]
    (when (and (ids/node-id? id) (cell/cell? (get (net/net-env n) id))) id)))

(defn cell-id [w target]
  (or (lookup-cell w target)
      (throw (ex-info "Unknown world cell" {:target target}))))

(defn current-evidence? [n evidence]
  (and (support/support? evidence) (not (support/unusable? evidence))
       (every? (fn [{:keys [source] :as p}]
                 (and (contains? (net/net-env n) source)
                      (= #{p} (into #{} (filter #(= source (:source %)))
                                    (state/states-of (net/network-cell-strongest n source))))))
               evidence)))

(defn observe [w target]
  (let [id (cell-id w target)
        n (network w)
        x (net/network-cell-strongest n id)
        v (base x)
        evidence (datum/support-of x)]
    {:cell id :value v :evidence evidence :versions (state/states-of x)
     :open? (value/nothing? x)
     :status (cond
               (value/nothing? v) :pending
               (not (current-evidence? n evidence)) :stale
               (value/contradiction? v) :contradiction
               :else :ready)}))

(defn inspect [w target]
  (let [id (cell-id w target)
        snap (topology/frozen-snapshot (network w))]
    (merge (observe w id) (topology/snapshot-node-info snap id)
           (topology/snapshot-neighbors snap id))))

(defn tell [target v] {:op :tell :cell target :value v})

(defn scalar? [v]
  (or (number? v) (string? v) (boolean? v) (keyword? v) (symbol? v)))

(defn- valid-action? [w {:keys [op cell value name] :as action}]
  ;; Only compact actions can enter history. Never retain a handle in a
  ;; caller-supplied annotation.
  (case op
    (:load :define :rewrite) (program/valid? #(lookup-cell w %) action)
    :spawn (= action {:op :spawn})
    :forget (and (= action {:op :forget :name name}) (or (string? name) (symbol? name))
                 (some? (lookup-cell w name)))
    :tell (and (= action (tell cell value))
               (some? (lookup-cell w cell))
               (scalar? value) (not (value/unusable? value)))
    false))

(defn- addition [w {:keys [cell value]}]
  (let [id (cell-id w cell)
        prior (net/network-cell-strongest (network w) id)]
    (when-not (value/nothing? prior)
      (throw (ex-info "A tell requires a fresh input and a concrete scalar" {:cell id})))
    (let [d (stamp/next-source-datum id prior value :active)]
      (session/cell-input id (publication/content (assoc d :premise-state (:support d)))))))

(defn merge-facts
  "Publish fixed scalar facts as independent root premises. Use the same
   support collection merge and strongest handler as a child situation tell."
  [s facts]
  (let [w (current s)
        inputs (mapv (fn [[port x]]
                       (let [action (tell port x)]
                         (when-not (valid-action? w action)
                           (throw (ex-info "Expected a scalar world fact" {})))
                         (addition w action))) facts)
        turn (session/advance s inputs)]
    (when (or (seq (:next-inputs turn)) (seq (:requests turn)))
      (throw (ex-info "World propagation must be pure" {})))
    (:session turn)))

(defn extend [^World w action]
  (when-not (valid-action? w action)
    (throw (ex-info "Invalid world action" {:op (:op action)})))
  (let [s (checkpoint w)
        frame (.-frame w)
        compact (case (:op action)
                  (:load :define :rewrite) (select-keys action [:op :name :source])
                  :spawn {:op :spawn}
                  :forget {:op :forget :name (:name action)}
                  :tell (tell (:cell action) (:value action)))
        history {:id (random-uuid) :parent (lineage w) :action compact}]
    (case (:op action)
      (:load :define :rewrite)
      (let [[child local] (program/install s frame (:source action))]
        (World. child local history))
      :tell (let [turn (session/advance s [(addition w action)])]
              (when (or (seq (:next-inputs turn)) (seq (:requests turn)))
                (throw (ex-info "World propagation must be pure" {})))
              (World. (:session turn) frame history))
      :spawn (World. s frame history)
      :forget
      (let [name (:name action)
            child (ids/new-node-id)
            slot (ids/new-node-id)
            declaration {:id child :cells {slot value/nothing}
                         :frames {child {:parent frame
                                         :bindings [[(symbol name) (env/cell-binding slot)]]}}}]
        (World. (session/extend-session s (session/session-extension declaration)) child history))
      (throw (ex-info "Unsupported world action" {:action action})))))

(defn sources [w]
  (->> (iterate :parent (lineage w)) (take-while map?)
       (keep #(get-in % [:action :source])) reverse vec))

(defn bindings [w] (vec (distinct (mapcat program/names (sources w)))))

(defn evaluate [^World w expression]
  (let [[s _ file] (program/install (checkpoint w) (.-frame w) expression)
        v (base (net/network-cell-strongest (session/network s) (session/source-result-cell s file)))]
    (when-not (and (scalar? v) (not (value/unusable? v)))
      (throw (ex-info "Expected a settled scalar projection" {})))
    v))

(defn diff [ancestor descendant]
  (loop [tip (lineage descendant) path ()]
    (cond (= :none tip) (throw (ex-info "Unrelated worlds" {}))
          (= (:id tip) (:id (lineage ancestor))) (vec path)
          :else (recur (:parent tip) (conj path (:action tip))))))

(defn child [s action]
  {:parent s :action action :world (extend (:world s) action)})

;; The private trial's snapshot is a capability to publish one checked addition.
;; A user-supplied map cannot write a cell via the trial operator.
(deftype Trial [input])
(def ^:private publish-trial
  (op/propagator-operator
   {:name 'world:publish-trial
    :activate (fn [n [in] _ _]
                (let [x (net/network-cell-strongest n in)]
                  (when (instance? Trial x)
                    (let [{:keys [cell-id update]} (.-input ^Trial x)]
                      [(message cell-id update)]))))}))

(def supported-projection
  (reify once/TraceProjection
    (project-trace [_ graph result]
      (let [x (net/network-cell-strongest graph result)]
        (when-not (scalar? (base x))
          (throw (ex-info "Disposable projection requires a scalar result" {})))
        (if (datum/layer-present? x :premise-state)
          (publication/content x) x)))))

(defn once-content [w action target]
  (when-not (and (= :tell (:op action)) (valid-action? w action))
    (throw (ex-info "Disposable worlds take a tell action" {})))
  (let [ctx (ids/new-node-id)
        graph (nb/install-cell (network w) ctx :private :private)]
    (:value
     (once/run-flat-gur-once
      graph ctx (session/binding-cell (checkpoint w) 'world:trial)
      [(cell-id w target)] supported-projection (ids/new-node-id)
      (Trial. (addition w action))))))

(defn once-value [w action target]
  (merge/strongest-value (once-content w action target) (network w)))

(defn data-operator
  "Plain immutable data needs no compound slot expansion. Delegate decorated
   inputs to the stock operator so support and scope transport are preserved."
  [f]
  (let [standard (op/operator-activate (basis/primitive-operator f))]
    (op/propagator-operator
     {:name :data
      :activate (fn [n ins [out] ctx]
                  (let [xs (mapv #(net/network-cell-strongest n %) ins)]
                    (cond
                      (some #(or (net/net? %) (datum/layer-present? % :base)) xs)
                      (standard n ctx ins out)
                      (some value/unusable? xs) []
                      :else [(message out (apply f xs))])))})))

(defn- target-operator
  "A direct open input denotes itself. A computed reference outside the
   checkpoint must arrive before sampling it."
  [name f]
  (op/propagator-operator
   {:name name
    :activate
    (fn [n ins [out] _]
      (let [args (mapv #(net/network-cell-strongest n %) (butlast ins))
            id (last ins)
            target (base (net/network-cell-strongest n id))]
        (if (some value/unusable? args)
          []
          (let [w (base (first args))
                ref (cond
                      (and (map? target) (:cell target)) (:cell target)
                      (or (ids/node-id? target) (string? target) (symbol? target)) target
                      (contains? (net/net-env (network w)) id) id)]
            (if ref [(message out (apply f (conj (mapv base args) ref)))] [])))))}))

(defn- primitive-bindings [port]
  (let [primitive data-operator]
    [['world:root (env/cell-binding port)]
     ['world:publish-trial publish-trial]
     ['world:extend (primitive extend)]
     ['situation:child (primitive child)]
     ['world:observe (target-operator 'world:observe observe)]
     ['world:inspect (target-operator 'world:inspect inspect)]
     ['world:action? (primitive valid-action?)]
     ['world:lineage (primitive lineage)]
     ['world:valid? (primitive #(current-evidence? (network %1) %2))]
     ['cell:reference
      (op/propagator-operator
       {:name 'cell:reference
        :activate (fn [_ [id] [out] _] [(message out id)])})]
     ['tell (op/propagator-operator
             {:name 'tell
              :activate (fn [n [id source] [out] _]
                          (let [v (net/network-cell-strongest n source)]
                            (if (value/unusable? v) []
                                [(message out (tell id (base v)))])))})]
     ['world:once (target-operator 'world:once once-content)]
     ['data:get (primitive #(get %1 %2 :none))]
     ['data:record (primitive hash-map)]
     ['data:vector (primitive vector)]
     ['data:add (primitive conj)]
     ['data:empty? (primitive empty?)]
     ['data:first (primitive first)]
     ['data:rest (primitive #(vec (rest %)))]
     ['data:reverse (primitive #(vec (reverse %)))]]))

(defn extension [port inputs]
  (ext/extension-bundle
   {:id ::world :effects []
    :bindings (into (primitive-bindings port)
                    (map (fn [[sym id]] [sym (env/cell-binding id)])) inputs)}))

(defn source [s file text]
  (session/extend-session
   s (session/session-extension {:id file :target (session/environment s)
                                 :files {file text}})))

(defn library [s path] (source s path (slurp (io/resource path))))

(defn prepare
  "Return a settled, unsampled session. Extra extensions are explicitly opt-in."
  ([] (prepare {} []))
  ([inputs extensions]
   (-> (session/create-session
        {:id (random-uuid) :run-id (random-uuid)
         :propagation-options {:max-steps 2000000 :timeout-ms 300000}
         :native-extensions (into [ttms/session-extension
                                   (extension (ids/new-node-id) inputs)] extensions)})
       (library "world/world.lain")
       (library "world/situation.lain"))))

(defn- sample [s frame]
  (let [port (session/binding-cell s 'world:root)]
    (when-not (value/nothing? (net/network-cell-strongest (session/network s) port))
      (throw (ex-info "Sample an unsampled session" {})))
    (:session (session/advance s [(session/cell-input port (at-frame s frame))]))))

(defn start [s] (sample s (session/environment s)))

(defn start-in
  "Sample a declaration scope from program/install. Both world:current
   and the returned World see that scope. Only later actions enter history."
  [s frame]
  (when-not (= (session/binding-cell s 'world:root)
               (session/scoped-binding-cell s frame 'world:root))
    (throw (ex-info "A declaration scope must inherit world:root" {})))
  (at-frame (sample s frame) frame))

(defn result [s file]
  (net/network-cell-strongest (session/network s) (session/source-result-cell s file)))
