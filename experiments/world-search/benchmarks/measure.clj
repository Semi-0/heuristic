(ns benchmarks.measure
  "Local runner instrumentation for both implementations. No global hooks."
  (:require [propagators.cell-evaluator :as evaluator]
            [propagators.compiler-2.session :as session]
            [propagators.helpers.task-queue :as queue]
            [propagators.message :as msg]
            [propagators.network :as net]
            [propagators.network-cache :as cache]
            [propagators.runner :as runner]
            [world.primitives :as world]
            [search.adapter :as search])
  (:import [java.lang.management ManagementFactory]))

(defn- allocated []
  (let [bean (ManagementFactory/getThreadMXBean)]
    (when (and (instance? com.sun.management.ThreadMXBean bean)
               (.isThreadAllocatedMemoryEnabled ^com.sun.management.ThreadMXBean bean))
      (.getThreadAllocatedBytes ^com.sun.management.ThreadMXBean bean
                                (.getId (Thread/currentThread))))))

(defn- counter [calls peak]
  (fn [advance]
    (fn [{:keys [tasks network] :as state} continuations]
      (when-not (queue/queue-empty? tasks)
        (vswap! calls inc)
        (vswap! peak max (count (net/net-env network))))
      (advance state continuations))))

(defn- monitor-withdrawals [events evaluate]
  (fn [id m n]
    ;; Count unique retracted versions at the source, not forwarded copies.
    (let [update (msg/message-value m)]
      (when (or (:support/observations update) (:support/states update))
        (doseq [premise (concat (:support/states update)
                                (mapcat :support (:support/observations update)))
                :when (and (= :retracted (:premises-status premise))
                           (= id (:source premise)))]
          (vswap! events conj premise))))
    (evaluate id m n)))

(defn- search-events [s metrics]
  (let [declaration #(:compiler-2/declaration-id (session/binding-value s %))
        policy (declaration 'ddb)
        classify (declaration 'classify)
        prior (volatile! nil)
        failed (volatile! false)]
    (fn [event data]
      (cond
        (= :contradiction event) (vswap! metrics update :conflicts inc)
        (= policy event) (do (vreset! failed true) (vswap! metrics update :ddb-calls inc))
        (= classify event)
        (let [a (:assignment data)]
          ;; A prefix can now fail before the next variable is assigned.
          ;; Count assignments removed by a jump as well as additions/changes.
          (when (and @failed @prior
                     (< 1 (count (remove #(= (a %) (@prior %))
                                         (keys (merge a @prior))))))
            (vswap! metrics update :multi-repairs inc))
          (vreset! failed false)
          (vreset! prior a))))))

(defn sample [{:keys [base run session]}]
  (let [activations (volatile! 0)
        peak (volatile! 0)
        withdrawals (volatile! #{})
        metrics (volatile! {:conflicts 0 :ddb-calls 0 :multi-repairs 0})
        event (when session (search-events session metrics))
        before (allocated)
        start (System/nanoTime)
        {:keys [network result]}
        (binding [runner/*advance-transform* (counter activations peak)
                  cache/*cache* nil
                  evaluator/*evaluate-cell* (monitor-withdrawals withdrawals evaluator/*evaluate-cell*)
                  search/*event* event]
          (run))
        elapsed (/ (- (System/nanoTime) start) 1e6)
        after (allocated)]
    {:result result
     :metrics (merge {:ms elapsed
                      :allocated-bytes (when (and before after) (- after before))
                      :activations @activations :withdrawals (count @withdrawals)
                      :base-nodes (count (net/net-env base))
                      :peak-nodes @peak
                      :retained-nodes (count (net/net-env network))}
                     (when session @metrics))}))

(defn additive [s]
  {:base (session/network s) :session s
   :run (fn []
          (let [done (world/start s)]
            {:network (session/network done)
             :result (world/base (world/result done "question"))}))})
