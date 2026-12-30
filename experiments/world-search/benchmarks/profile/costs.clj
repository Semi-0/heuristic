(ns benchmarks.profile.costs
  "Exclusive cost of building continuation templates, invoking them and
   settling the nested world additions. Run in a dedicated single-thread JVM."
  (:require [benchmarks.cases :as cases]
            [benchmarks.measure :as measure]
            [benchmarks.profile.common :as common]
            [propagators.compiler-2.session :as session]
            [propagators.helpers.task-queue :as queue]
            [propagators.runner :as runner]
            [search.adapter :as search]
            [world.primitives :as world]))

(def steps
  '[enter generate-alternatives propose publish classify answer succeeded ascend
    ddb learn-nogood reuse-nogood select-repair accumulate-reason resolve-conflicts finish])

(defn counters [steps]
  (into {} (for [k (into steps [:templates :world :total])]
             [k (long-array 4)])))

(defn timed [calls rows k f x y]
  (let [^longs row (get rows k)
        before @calls b (common/allocated) t (System/nanoTime)
        v (f x y)
        ns (- (System/nanoTime) t)]
    (aset row 0 (inc (aget row 0)))
    (aset row 1 (+ (aget row 1) ns))
    (aset row 2 (+ (aget row 2) (- (common/allocated) b)))
    (aset row 3 (+ (aget row 3) (- @calls before)))
    v))

(defn- count-activations [calls]
  (fn [advance]
    (fn [state continuations]
      (when-not (queue/queue-empty? (:tasks state)) (vswap! calls inc))
      (advance state continuations))))

(defn- exclusive [rows]
  ;; publish calls world:extend once. Deduct its elapsed time, bytes and
  ;; activations before adding the independent buckets.
  (let [rows (update-vals rows vec)
        world (:world rows)
        _ (assert (= (first world) (first (get rows 'publish))))
        adjusted (update rows 'publish #(mapv - % (assoc world 0 0)))
        residual (reduce #(mapv - %1 %2) (:total adjusted) (vals (dissoc adjusted :total)))]
    (assoc adjusted :outside (assoc residual 0 1))))

(defn profile [fixture calls rows names arm check repetitions]
  (let [build @#'search/application
        invoke @#'search/invoke
        step (volatile! nil)]
    ;; Wrap the experiment's two internal boundaries for this solve only.
    ;; No compiler, cell merge or contradiction handler is redefined.
    (with-redefs-fn
      {#'search/application #(timed calls rows :templates build %1 %2)
       #'search/invoke #(timed calls rows @step invoke %1 %2)}
      (fn []
        (binding [runner/*advance-transform* (count-activations calls)
                  search/*event* (fn [id _] (when-not (keyword? id) (vreset! step (get names id :local))))]
          (doseq [trial (range -1 repetitions)]
            (doseq [^longs row (vals rows)] (java.util.Arrays/fill row (long 0)))
            (let [output (timed calls rows :total (fn [run _] (run)) (:run arm) nil)
                  result (:result output)
                  _ (check fixture arm result)
                  metrics (exclusive rows)]
              (assert (= (:tells result) (first (:world metrics))))
              (assert (= (:recoveries result) (first (get metrics 'ddb))))
              (prn {:case (:case fixture) :trial trial :costs metrics})
              (flush))))))))

(defn -main [& _]
  (let [calls (volatile! 0)
        rows (counters (conj steps :local))
        add world/extend
        ;; prepare captures its world:extend binding. Restore the Var before running.
        library (with-redefs [world/extend #(timed calls rows :world add %1 %2)]
                  (search/prepare))
        names (into {} (for [sym steps]
                         [(:compiler-2/declaration-id (session/binding-value library sym)) sym]))]
    (doseq [fixture cases/cases]
      (profile fixture calls rows names
               (measure/additive (search/question library (cases/source fixture))) common/check 3)))
  (shutdown-agents))
