(ns observatory.loss-test
  "Connected search against a loopback provider that can outlive its client."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is use-fixtures]]
            [observatory.agents :as agents]
            [observatory.allocated-team :as team]
            [observatory.allocated-team-test :as harness]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote-test :as fixture]
            [observatory.allocation-trace :as public]
            [observatory.main :as main]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]))

(use-fixtures :once harness/with-team)

(def task tasks/synthesis)
(def pair
  "(define candidate (network [role brief]
       (job role (data:vector) (data:vector \"factorial\") brief)))
   (define accepted (compete \"factorial\"
       (candidate \"first\" \"Probe direct recursion.\")
       (candidate \"backup\" \"Try an alternate recurrence.\")))")

(defn- with-team [slots plan run]
  (let [shared (pool/open slots)
        prompts (atom {})
        identify (fn [body]
                   (let [text (get-in body [:messages 1 :content])
                         role (cond
                                (str/includes? text "Write executable Lain source") "architect"
                                (str/includes? text "Hold this request.") "slow"
                                (str/includes? text "Try an alternate recurrence.") "backup"
                                :else "drop")]
                     (swap! prompts update role (fnil conj []) text)
                     role))]
    (fixture/with-provider ["architect" "drop" "backup" "slow"]
      (fn [{:keys [endpoint allow] :as provider}]
        (allow "architect")
        (run (assoc provider :shared shared :prompts prompts
                     :invoke (team/completions {:pool shared :endpoint endpoint :model "fixture"
                                                :disconnect-on-cancel? true
                                                :timeout-ms 30000}))))
      {:identify identify :reply #(if (= % "architect") plan (get-in task [:ports "factorial" :source]))})))

(defn- typed [events kind] (filter #(= kind (:type %)) events))

(defn- verified! [{:keys [status metrics events ledger]}]
  (is (= :accepted status))
  (is (= [3 22 1 0 [720 6] 21]
         (mapv metrics [:calls :tokens :provider-losses :backjumps :held :remaining])))
  (is (= ["first"] (mapv :id (typed events :unavailable))))
  (is (= ["backup"] (mapv :id (typed events :checked))))
  (is (= ["backup"] (mapv :winner (typed events :promote))))
  (is (= ["architect" "backup"] (mapv :id (typed events :reply))))
  (is (:sealed (last ledger))))

(deftest surviving-peer-verifies-before-provider-release
  (with-team 2 (str pair (harness/policy harness/ready))
    (fn [{:keys [invoke started ids peak running allow observe release shared prompts]}]
      (let [sink (fn [{:keys [type awaiting slots admitted]}]
                   (when (and (= type :admit) (= ["first"] awaiting))
                     (is (started "backup"))
                     (is (= 2 (running)))
                     (is (and (zero? slots) (empty? admitted)))
                     (allow "backup")))
            {:keys [ledger metrics events] :as run} (harness/solve task invoke {:sink sink})
            id (@ids "drop")]
        (verified! run)
        (is (= 2 @peak))
        (is (= 1 (running) (:awaiting-release metrics) (count (:unconfirmed (last ledger)))))
        (is (= #{id} (pool/unresolved shared)))
        (is (= "stale" (:status (pool/report! shared (observe id)))))
        (is (release "drop"))
        (is (= "released" (:status (pool/report! shared (observe id)))))
        (is (= "stale" (:status (pool/report! shared (observe id)))))
        (is (empty? (pool/unresolved shared)))
        (is (not-any? #(.contains (trace/encode [events ledger]) %) (vals @ids)))
        (is (not (re-find #"factorial|alternate recurrence|backup" (trace/encode ledger))))
        (when (= :accepted (:status run))
          (let [graph (harness/saved "loss" events)
                leases (harness/saved "loss-leases" ledger)]
            (harness/replay! task graph leases)
            (is (= {"architect" 1 "drop" 1 "backup" 1} (update-vals @prompts count)))
            (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
              (site/export! (io/file dir "loss.html")
                            [{:name "loss.jsonl" :events graph}
                             {:name "loss-leases.jsonl" :events leases}]))))))))

(deftest release-wakes-the-latest-policy
  ;; The same policy changes its preference when it sees the unavailable
  ;; author. Merely requesting the backup cannot reclaim a physical slot.
  (with-team 1 (str pair (harness/policy
                           "(if (data:empty? (data:get (data:get b :roster) :unavailable))
                              (data:vector \"first\") (data:vector \"backup\"))"))
    (fn [{:keys [invoke shared ids observe release allow prompts peak]}]
      (allow "backup")
      (let [sink (fn [{:keys [type awaiting slots admitted credits remaining]}]
                   (when (and (= :admit type) (seq awaiting))
                     (is (= [["first"] 0 [] ["backup"] 22] [awaiting slots admitted credits remaining]))
                     (is (nil? (@ids "backup")))
                     (is (release "drop"))
                     (let [receipt (observe (@ids "drop"))]
                       (is (= "queued" (:status (pool/report! shared receipt))))
                       (is (= "stale" (:status (pool/report! shared receipt))))
                       (is (= 1 (:outside (pool/snapshot (pool/session shared))))))))
            {:keys [events metrics ledger] :as run} (harness/solve task invoke {:sink sink})
            ack (first (filter #(= "confirmed" (:outcome %)) events))]
        (verified! run)
        (is (= 1 @peak (:provider-releases metrics)))
        (is (= 0 (:awaiting-release metrics) (:outside (pool/snapshot (pool/session shared)))))
        (is (str/includes? (str (first (@prompts "backup"))) "first is unavailable"))
        (is (= ["unconfirmed" "confirmed" "accepted"] (mapv :outcome (typed events :arrival))))
        (is (= ["unavailable" nil nil] (mapv :disposition (typed events :arrival))))
        (is (some #(= "confirmed" (:action %)) ledger))
        (when ack
          (harness/replay! task (harness/saved "reassigned" events)
                           (harness/saved "reassigned-leases" ledger))
          (let [forged (assoc-in events [(:seq ack) :request 0] 900)
                stopped (harness/solve task (agents/playback forged) {:mode :replay})]
            (is (= :unexpected-arrival (get-in stopped [:metrics :reason])))))
        (is (= {"architect" 1 "drop" 1 "backup" 1} (update-vals @prompts count)))))))

(deftest no-alternative-and-no-fabricated-failure
  (with-team 1 (str (tasks/control-plan task :team) (harness/policy harness/ready))
    (fn [{:keys [invoke shared ids observe release]}]
      (let [{:keys [events status ledger metrics]} (harness/solve task invoke)
            events (harness/saved "stranded" events)
            ledger (harness/saved "stranded-leases" ledger)
            replay (harness/solve task (agents/playback events) {:mode :replay})]
        (is (= :stopped status (:status replay)))
        (is (= [:provider-unconfirmed 2 0 1] (mapv metrics [:reason :calls :backjumps :awaiting-release])))
        (is (:stranded (last (typed events :admit))))
        (is (empty? (typed events :checked)))
        (is (not-any? :sealed ledger))
        (is (:stranded (public/replay (get-in harness/*ctx* [:allocation :prepared]) ledger)))
        (is (nil? (main/compare-runs events (:events replay))))
        (is (= #{(@ids "drop")} (pool/unresolved shared)))
        (is (release "drop"))
        (is (= "released" (:status (pool/report! shared (observe (@ids "drop"))))))))))

(deftest cancellation-after-verification-is-never-a-refutation
  (with-team 2 (str (str/replace pair "Probe direct recursion." "Hold this request.") (harness/policy harness/ready))
    (fn [{:keys [invoke started allow ids shared release observe running]}]
      (let [sink (fn [{:keys [type id]}]
                   (when (and (= :dispatch type) (= id "backup"))
                     (is (started "slow"))
                     (allow "backup")))
            {:keys [status metrics events ledger]} (harness/solve task invoke {:sink sink})]
        (is (= :accepted status))
        (is (= ["accepted" "unconfirmed"] (mapv :outcome (typed events :arrival))))
        (is (= "retired" (:disposition (last (typed events :arrival)))))
        (is (empty? (typed events :unavailable)))
        (is (= ["first"] (mapv :id (typed events :retire))))
        (is (= ["verified" "unconfirmed"] (mapv :action (take-last 2 ledger))))
        (is (= 0 (:backjumps metrics)))
        (is (= 1 (:awaiting-release metrics) (running)))
        (is (release "slow"))
        (is (= "released" (:status (pool/report! shared (observe (@ids "slow"))))))
        (when (= :accepted status)
          (harness/replay! task (harness/saved "cancelled" events)
                           (harness/saved "cancelled-leases" ledger)))))))
