(ns observatory.outcome-test
  "Verified outcomes can revise an authored policy without granting proof authority."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is use-fixtures]]
            [observatory.allocated-team-test :as harness]
            [observatory.isolate :as isolate]
            [observatory.main :as main]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]))

;; The bounded worker has a cumulative CPU limit. Each solve and its
;; replay use one isolated worker, as they do outside the test harness.
(use-fixtures :each harness/with-team)

(def base {:event 8 :pass false :check "sum" :goals ["input" "total"]
           :authors ["original" "other"] :versions [3 4] :turns [1 1]})
(def measured (assoc base :event 14 :pass true :authors ["backup" "other"]
                         :versions [5 4] :turns [7 1]))
(def prior {:failure 8 :turn 7 :outcomes [base]
            :roster {:authors ["original" "backup" "other"] :goals ["input" "input" "total"]
                     :ready ["original" "backup"] :running [] :repair ["original" "backup"]
                     :done ["total"] :withdrawn [] :reopened ["original" "backup"]}})

(deftest exact-verdict
  (let [ctx harness/*ctx*
        program (str (get-in ctx [:allocation :prepared :author])
                     "\n(define accepted (data:vector))
                      (define wake-on (data:vector))
                      (define on-wake
                        (allocation:after (allocation:track strategy:observations \"backup\")
                          (network [row events b]
                            (data:record :plan row))))")
        query (fn [xs]
                (isolate/query! (:worker ctx)
                  {:plan program :origin [prior] :observations {:outcomes xs}}))
        result (query [base measured])]
    (is (= measured (:plan result)) (pr-str result))
    (is (= (assoc measured :pass false) (:plan (query [(assoc measured :pass false)]))))
    (doseq [row [(assoc measured :check "other")
                 (assoc measured :authors ["original" "other"])
                 (assoc measured :turns [6 1])
                 (assoc measured :versions [5 6])
                 (assoc measured :goals ["third" "total"])
                 (assoc measured :event 5)]]
      (is (= :none (:plan (query [row]))) (str row)))
    (is (= :none (:plan (query []))))
    (is (= measured (:plan (query [(assoc measured :versions [5 7] :event 10) measured]))))
    (doseq [xs [[measured base] [base base] [(assoc measured :pass 1)]
                [(assoc measured :versions [3])] [(assoc measured :turns [0 1])]
                [(assoc measured :check "bad\"name")] [(assoc measured :answers ["x"])]
                [(assoc measured :goals ["input" "input"])]]]
      (is (string? (:error (query xs))) (str xs)))))

(def plan
  (str "(define independent
          (network [role port brief] (job role (data:vector) (data:vector port) brief)))
        (define accepted
          (all-goals
            (compete \"bicycles\"
              (independent \"direct\" \"bikes\" \"Solve for bicycles directly.\")
              (independent \"missing\" \"bikes\" \"Count missing wheels.\"))
            (compete \"tricycles\"
              (independent \"linear\" \"trikes\" \"Solve for tricycles directly.\")
              (independent \"extra\" \"trikes\" \"Count extra wheels.\"))))\n"
       (tasks/resource "repair-rules") "\n" (tasks/resource "learn-repair")))

(defn run-repairs [first-repair]
  (let [prompts (atom [])
        invoke (fn [{:keys [id job revision prompt]}]
                 (swap! prompts conj prompt)
                 {:source
                  (cond
                    (nil? job) plan
                    (and (= id "direct") (= 1 revision)) "(define bikes (network [n w] 4))"
                    (and (= id "direct") (= 2 revision)) first-repair
                    (and (= id "linear") (= 1 revision)) "(define trikes (network [n w] 3))"
                    :else (tasks/scripted tasks/counts job true))})]
    (assoc (harness/solve tasks/counts invoke {:capacity 1}) :prompts @prompts)))

(defn- typed [events kind] (filterv #(= kind (:type %)) events))

(deftest transfer-after-failure
  ;; The same locally valid bytes recur. DDB can refute the combination
  ;; again without repeating the joint effect, even on a different lease.
  (let [{:keys [status metrics events ledger prompts]} (run-repairs "(define bikes (network [n w] 4))")
        graph (harness/saved "transfer" events)
        leases (harness/saved "transfer-leases" ledger)
        choices (filterv :trials events)
        jumps (typed events :reopen)
        checks (typed events :joint)]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (= [4 5 19] (:held metrics)))
      (is (= 6 (:calls metrics) (count prompts)))
      (is (= 3 (:backjumps metrics)))
      (is (= ["architect" "direct" "direct" "missing" "linear" "extra"]
             (mapv :id (typed events :dispatch))))
      (is (= [false true false] (mapv :reused jumps)))
      (is (= {:id "direct" :revision 1} (:reused (second (typed events :checked)))))
      (is (= [false true false true] (mapv :pass checks)))
      (is (= [["direct"] ["missing"] ["extra"]] (mapv :admitted choices)))
      (is (= [[["direct"] ["missing"]] [["missing"]] [["extra"]]] (mapv :trials choices)))
      (is (= [nil (:seq (second jumps)) (:seq (second checks))] (mapv :basis choices)))
      (is (= (:versions (first jumps)) (:versions (second jumps))))
      (is (= [(:turn (first choices))] (:turns (second jumps))))
      (is (= [(:turn (second choices))] (:turns (second checks))))
      (is (= ["load" "rewrite"] (mapv :op (:strategy (last choices)))))
      (is (not-any? :strategy (take (:seq (second checks)) events)))
      (is (= [(:seq (second checks)) (:seq (second checks))]
             (mapv :basis (filter :strategy events))))
      (is (= ["linear"] (get-in (last choices) [:repair-context :displaced])))
      (is (every? (set (:ready (last choices))) ["linear" "extra"]))
      (is (not-any? #(str/includes? % "(bikes 9 23)") prompts))
      (is (not (re-find #"missing|direct|extra|preference|bike-count" (trace/encode leases))))
      (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
        (site/export! (io/file dir "transfer.html")
                      [{:name "transfer.jsonl" :events graph}
                       {:name "transfer-leases.jsonl" :events leases}]))
      (harness/replay! tasks/counts graph leases)
      (doseq [[idx field] [[(:seq (last choices)) :basis] [(:seq (second jumps)) :turns]
                           [(:seq (second checks)) :authors] [(:seq (first choices)) :turn]]]
        (is (thrown? Exception (main/compare-runs graph (assoc-in graph [idx field] nil))))))))

(deftest transfer-after-success
  ;; Only the first repair reply differs. The second goal presents the
  ;; same evidence and the same two available authors to this policy.
  (let [{:keys [status metrics events ledger]} (run-repairs (get-in tasks/counts [:ports "bikes" :source]))
        choices (filterv :trials events)
        checks (typed events :joint)
        graph (harness/saved "incumbent" events)
        leases (harness/saved "incumbent-leases" ledger)]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (= [[4 5 19] 5 2] (mapv metrics [:held :calls :backjumps])))
      (is (= ["architect" "direct" "direct" "linear" "linear"]
             (mapv :id (typed events :dispatch))))
      (is (= [false true false true] (mapv :pass checks)))
      (is (= [[["direct"] ["missing"]] [["linear"]]] (mapv :trials choices)))
      (is (= ["linear" "extra"] (:ready (last choices))))
      (is (= ["linear"] (get-in (last choices) [:repair-context :displaced])))
      (is (= ["load"] (mapv :op (:strategy (last choices)))))
      (is (= (:seq (second checks)) (:basis (last choices))))
      (harness/replay! tasks/counts graph leases))))

(deftest invalid-citation-cannot-dispatch
  (let [source (str (tasks/control-plan tasks/fleet :team)
                    "\n(define wake-on (data:vector))
                     (define on-wake (network [events b]
                       (data:put (allocation:resample
                         (allocation:workers b (data:get (data:get b :roster) :ready) 1000))
                         :basis 1)))")
        {:keys [status metrics events]} (harness/solve tasks/fleet (constantly {:source source}))]
    (is (= :stopped status))
    (is (= :invalid-allocation (:reason metrics)))
    (is (= ["architect"] (mapv :id (typed events :dispatch))))
    (is (empty? (typed events :admit)))))

(deftest batched-outcomes-retain-independent-networks
  ;; Two completed claims can be visible on a single wake. Sample the
  ;; retained networks on a fresh input to check their lexical identities.
  (let [ctx harness/*ctx*
        other {:event 9 :check "area" :goals ["height"] :authors ["left"]
               :turns [3] :versions [6] :pass false}
        correct (assoc other :event 12 :turns [8] :versions [7] :pass true)
        initial (assoc prior :outcomes [base other])
        source (str (get-in ctx [:allocation :prepared :author])
                    "\n" (slurp (io/resource "observatory/pending.lain"))
                    "\n(define accepted (data:vector))
                     (define wake-on (data:vector))
                     (define first-claim
                       (data:put (allocation:track strategy:observations \"backup\")
                          :rule (network [x] (+ x 1))))
                     (define second-claim
                       (data:record :base (data:first (data:rest
                         (data:get strategy:observations :outcomes)))
                         :goal \"height\" :role \"left\" :turn 8 :rule (network [x] (* x 2))))
                     (define on-wake
                       (network [events b]
                         (let-cell [rows hits trial failure]
                           (define rows (allocation:collect (data:vector first-claim second-claim) b))
                           (define hits (allocation:remember (data:record) (data:get rows :passed)))
                           (define trial (network [goal]
                             (let-cell [hit]
                               (define hit (data:get hits goal))
                               (if (= hit :none) :none
                                 ((data:get hit :rule) (data:get b :sample))))))
                           (define failure (allocation:refuted rows b))
                           (data:record :plan
                             (data:vector (trial \"input\") (trial \"height\")
                               (data:column (data:get rows :pending) :role)
                               (if (= failure :none) :none (data:get failure :role)))))))")
        query (fn [xs failure]
                (let [reply (isolate/query! (:worker ctx)
                              {:plan source :origin [initial]
                               :observations {:outcomes xs :failure failure :sample 7}})]
                  (or (:plan reply) (:error reply))))
        bad (assoc measured :pass false)]
    (is (= [8 14 [] :none] (query [correct measured] 0)))
    (is (= [8 14 [] :none] (query [measured (assoc correct :event 16)] 0)))
    (is (= [:none 14 ["backup"] :none] (query [correct (assoc measured :turns [2 1])] 0)))
    (is (= [:none 14 [] "backup"] (query [correct bad] 14)))
    (is (= [:none 14 [] :none] (query [correct bad] 8)))))
