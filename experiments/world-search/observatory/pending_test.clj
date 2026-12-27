(ns observatory.pending-test
  "Independent repair claims survive concurrent arrivals and DDB backjumps."
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [observatory.allocated-team-test :as harness]
            [observatory.allocation-trace :as public]
            [observatory.main :as main]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace])
  (:import [java.util.concurrent CountDownLatch TimeUnit]))

(defn plan [covered?]
  (str "(define independent
          (network [role port brief] (job role (data:vector) (data:vector port) brief)))
        (define accepted
          (all-goals
            (all-goals
              (compete \"bicycles\"
                (independent \"direct\" \"bikes\" \"Solve for bicycles directly.\")
                (independent \"missing\" \"bikes\" \"Count missing wheels.\"))
              (compete \"tricycles\"
                (independent \"linear\" \"trikes\" \"Solve for tricycles directly.\")
                (independent \"extra\" \"trikes\" \"Count extra wheels.\")))
            (job \"total\" (data:vector \"bicycles\" \"tricycles\")
                 (data:vector \"wheels\") \"Compute the wheel total from both counts.\")))\n"
       (slurp (io/resource "observatory/pending.lain")) "\n"
       (slurp (io/resource "observatory/coverage.lain")) "\n"
       (tasks/resource "repair-rules") "\n" (tasks/resource "parallel-repair")
       "\n(define on-wake (learn-concurrently (data:record) (data:vector) "
       (if covered? "(allocation:per-goal allocation:workers)" "allocation:workers") "))"))

(defn- wait-for [^CountDownLatch gate]
  (when-not (.await gate 75 TimeUnit/SECONDS)
    (throw (ex-info "Missing peer event" {}))))

(defn- scripted [pass-first? covered?]
  ;; Delay replies until the journal shows the other repair is actually
  ;; in flight. No timing assumptions about the compiler or worker pool.
  (let [bike-start (CountDownLatch. 1)
        trike-start (CountDownLatch. 1)
        trike-pass (CountDownLatch. 1)
        bike-replaced (CountDownLatch. 1)
        sink (fn [{:keys [type id revision pass]}]
               (case [type id revision]
                 [:dispatch "direct" 2] (.countDown bike-start)
                 [:dispatch "linear" 2] (.countDown trike-start)
                 [:dispatch "missing" 1] (.countDown bike-replaced)
                 nil)
               (when (and (= :joint type) (= id "trike-count") pass)
                 (.countDown trike-pass)))
        invoke (fn [{:keys [id job revision]}]
                 {:source
                  (case [id revision]
                    ["architect" 1] (plan covered?)
                    ["direct" 1] "(define bikes (network [n w] 4))"
                    ["linear" 1] (do (wait-for bike-start) "(define trikes (network [n w] 3))")
                    ["direct" 2] (do (wait-for (if pass-first? trike-pass trike-start))
                                     "(define bikes (network [n w] 4))")
                    ["linear" 2] (do (when-not pass-first? (wait-for bike-replaced))
                                     (tasks/scripted tasks/tally job true))
                    ["missing" 1] (do (wait-for trike-pass) (tasks/scripted tasks/tally job true))
                    (tasks/scripted tasks/tally job true))})]
    (harness/solve tasks/tally invoke {:capacity 2 :sink sink})))

(defn exercise! [pass-first? covered?]
  (let [name (if pass-first? "pass-first" "failure-first")
        result (atom nil)]
    ;; Fresh child per solve keeps the cumulative CPU limit independent
    ;; of the additional computational replay.
    (harness/with-team #(reset! result (scripted pass-first? covered?)))
    (let [{:keys [status metrics events ledger]} @result
          graph (harness/saved name events)
          leases (harness/saved (str name "-leases") ledger)
          typed (fn [kind] (filterv #(= kind (:type %)) events))
          choices (filterv :trials events)
          jumps (typed :reopen)
          checks (typed :joint)
          passes (filterv :pass checks)
          learned (mapcat :learned events)
          waiting (filterv :covered events)
          grants (typed :admit)]
      (is (= :accepted status) name)
      (when (= :accepted status)
        (is (= [[4 5 19 23] 7 3] (mapv metrics [:held :calls :backjumps])))
        (is (= ["architect" "direct" "linear" "direct" "linear" "missing" "total"]
               (mapv :id (typed :dispatch))))
        (is (= ["direct" "linear"] (:admitted (first grants))))
        (is (= [["linear"] ["direct"]] (mapv :active (take 2 choices))))
        (is (= [["direct"] ["linear"] ["missing"]] (mapv :admitted choices)))
        (is (= [[["direct"] ["missing"]] [["linear"] ["extra"]] [["missing"]]]
               (mapv :trials choices)))
        (is (= [false false true] (mapv :reused jumps)))
        (is (= ["bicycles" "tricycles" "bicycles"] (mapv :pivot jumps)))
        (is (= [false false true true] (mapv :pass checks)))
        (is (= ["trike-count" "bike-count"] (mapv :id passes)))
        (is (= pass-first? (< (:seq (first passes)) (:seq (last jumps)))))
        (is (= (if pass-first? [] ["linear"]) (:active (last choices))))
        (is (= [(:turn (first choices))] (:turns (last jumps))))
        (is (= [(:turn (second choices))] (:turns (first passes))))
        (is (= [(:turn (last choices))] (:turns (second passes))))
        (is (= [nil nil (:seq (last jumps))] (mapv :basis choices)))
        (is (= (mapv :seq passes) (mapv :basis learned)))
        (is (= ["tricycles" "bicycles"] (mapv :goal learned)))
        (is (= ["linear" "missing"] (mapv :role learned)))
        (is (= (mapv (comp first :turns) passes) (mapv :turn learned)))
        (is (= [["load"] ["load" "rewrite"]] (mapv #(mapv :op (:strategy %)) learned)))
        (is (= ["total"] (:admitted (last grants))))
        (is (= ["bicycles" "tricycles"] (:done (last grants))))
        (is (= 2 (:peak-requests metrics)))
        (is (= (if covered? 5 6) (count (filter :callback-ms grants))))
        (is (= (if covered? 1 0) (count waiting)))
        (is (= (count (remove :consume grants)) (count (filter :proposal leases))))
        (when covered?
          (let [skipped (first waiting)
                batch (first (filter :learned events))]
            (is (= [(if pass-first? "direct" "missing")] (:active skipped)))
            (is (and (:consume skipped) (empty? (:admitted skipped)) (nil? (:callback-ms skipped))))
            (is (= 1 (count (filter :covered leases))))
            (is (= (if pass-first? 1 2) (count (:learned batch))))
            (is (= (if pass-first? ["missing"] ["total"]) (:admitted batch)))
            (is (= (if pass-first? (:seq (last jumps)) (:seq (first passes))) (:basis batch)))
            (is (thrown? Exception (main/compare-runs graph (update graph (:seq skipped) dissoc :covered))))
            (is (thrown? Exception (main/compare-runs graph (update graph (:seq batch) dissoc :learned))))))
        (is (not (re-find #"direct|missing|preference|linear|trike-count" (trace/encode leases))))
        (doseq [g grants :when (:callback-ms g)]
          (let [{:keys [render extend observe project result]} (:phases-ns g)]
            (is (<= 0 (+ render extend observe project) result))))
        (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
          (site/export! (io/file dir (str name ".html"))
                        [{:name (str name ".jsonl") :events graph}
                         {:name (str name "-leases.jsonl") :events leases}]))
        (harness/with-team
          (fn []
            (harness/replay! tasks/tally graph leases)
            (when covered?
              (let [prepared (get-in harness/*ctx* [:allocation :prepared])
                    record (first (filter :covered leases))]
                (is (thrown? Exception (public/replay prepared
                                         (update leases (:seq record) dissoc :covered))))
                (is (thrown? Exception (public/replay prepared
                                         (assoc-in leases [(:seq record) :offer :coverage] []))))))))))))

(deftest success-while-peer-repairs (exercise! true false))
(deftest failure-while-peer-repairs (exercise! false false))
