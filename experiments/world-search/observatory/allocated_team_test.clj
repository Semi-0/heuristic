(ns observatory.allocated-team-test
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is use-fixtures]]
            [observatory.agents :as agents]
            [observatory.allocated-team :as team]
            [observatory.allocation :as allocation]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote-test :as fixture]
            [observatory.allocation-trace :as public]
            [observatory.controller :as controller]
            [observatory.engine :as engine]
            [observatory.isolate :as isolate]
            [observatory.main :as main]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace])
  (:import [java.util.concurrent CountDownLatch TimeUnit]))

(def ^:dynamic *ctx* nil)

(defn with-team [tests]
  (let [worker (isolate/open!)]
    (try
      (let [base (controller/prepare)]
        (binding [*ctx* (assoc base :worker worker :trace? false
                               :allocation {:prepared (allocation/prepare (:library base))})]
          (tests)))
      (finally (isolate/close! worker)))))

(use-fixtures :once with-team)

(def ready "(data:get (data:get b :roster) :ready)")

(defn policy [order]
  (str "\n(define wake-on (data:vector))\n"
       "(define on-wake (allocation:watch (network [b] (allocation:workers b "
       order " 30000))))"))

(defn author [task rule]
  (let [script (agents/scripted task :team)]
    (fn [request]
      (cond-> (script request)
        (= "architect" (:id request)) (update :source str rule)))))

(defn solve [task invoke & [opts]]
  (let [journal (trace/journal nil nil)
        result (engine/execute (merge (assoc-in *ctx* [:allocation :journal] journal)
                                      {:task task :invoke invoke} opts))]
    (when-not (= :accepted (:status result))
      (prn (:metrics result) (map :reason (filter #(= :rejected (:type %)) (:events result)))))
    (assoc result :ledger @(:events journal))))

(defn saved [name events]
  (if-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
    (let [file (io/file dir (str name ".jsonl"))]
      (trace/record! file (fn [emit] (doseq [e events] (emit e))))
      (trace/read-events file))
    events))

(defn replay! [task events ledger]
  (let [replayed (solve task (agents/playback events) {:mode :replay})
        logical #(mapv (fn [e] (dissoc e :ms)) %)]
    (is (= :accepted (:status replayed)))
    (is (nil? (main/compare-runs events (:events replayed))))
    (is (= (logical ledger) (logical (:ledger replayed))))
    (is (:sealed (public/replay (get-in *ctx* [:allocation :prepared]) ledger)))))

(deftest misleading-pass
  ;; Leave one slot idle. Once a joint check fails, admit the unrelated
  ;; author alongside decoder repair. The two must make concurrent progress.
  (let [task tasks/assembly
        independent (CountDownLatch. 1)
        script (author task (policy (str "(if (= (data:get b :backjumps) 0)"
                                         " (data:vector \"digits\" \"arithmetic\") " ready ")")))
        repair (atom nil)
        invoke (fn [{:keys [kind prompt] :as req}]
                 (when (= :repair kind)
                   (reset! repair prompt)
                   (when-not (.await independent 25 TimeUnit/SECONDS)
                     (throw (ex-info "Independent verification stalled" {}))))
                 (script req))
        sink (fn [{:keys [type id pass]}]
               (when (and (= :joint type) (= id "operator-law") pass)
                 (.countDown independent)))
        {:keys [status metrics events ledger]} (solve task invoke {:sink sink})
        typed (fn [kind] (filter #(= kind (:type %)) events))
        jump (first (typed :reopen))]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (= [6 1 1 18 [4 -9 72 13] 6 18 2]
             (mapv metrics [:calls :repairs :backjumps :checks :held :premises :remaining :peak-requests])))
      (is (every? :pass (typed :checked)))
      (is (= [["decode-and-add" false] ["operator-law" true] ["decode-and-add" true]]
             (mapv (juxt :id :pass) (typed :joint))))
      (is (= ["arithmetic"] (:retained jump)))
      (is (= ["digits" "interpreter" "decode-and-add"] (:invalidated jump)))
      (is (= {"architect" 1 "digits" 2 "arithmetic" 1 "interpreter" 1 "symbols" 1}
             (frequencies (map :id (typed :dispatch)))))
      (is (str/includes? @repair "returned 10, expected 9"))
      (is (not (str/includes? @repair "(interpret 57 45 53)")))
      (is (= 1 (:idle (first (typed :admit)))))
      (is (= ["digits" "arithmetic"] (:admitted (first (typed :admit)))))
      (is (some #(and (> (:seq %) (:seq jump)) (= #{"symbols" "digits"} (set (:admitted %))))
                (typed :admit)))
      (is (= "verified" (:action (last ledger))))
      (is (not (re-find #"digits|arithmetic|number|interpret" (pr-str ledger))))
      (let [graph (saved "assembly" events)
            leases (saved "leases" ledger)]
        (replay! task graph leases)
        (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
          (site/export! (io/file dir "index.html")
                        [{:name "assembly.jsonl" :events graph}
                         {:name "leases.jsonl" :events leases}]))))))

(deftest different-domain-and-failed-final-verifier
  (let [task tasks/fleet
        invoke (author task (policy ready))
        {:keys [status metrics events ledger]} (solve task invoke)]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (= [7 17] (:held metrics)))
      (is (= 1 (:backjumps metrics)))
      (replay! task events ledger))
    (let [unsafe (assoc-in task [:held 0 1] 8)
          failed (solve unsafe invoke)]
      (is (= :stopped (:status failed)))
      (is (= :integration-failed (get-in failed [:metrics :reason])))
      (is (false? (:pass (first (filter #(= :join (:type %)) (:events failed))))))
      (is (not-any? :sealed (:ledger failed))))))

(deftest stale-dependent-cannot-survive-a-backjump
  ;; Even a policy which asks to keep every role cannot keep a ticket
  ;; whose supporting observation was withdrawn. The old worker returns
  ;; a well-formed but incorrect program when interrupted.
  (let [task tasks/assembly
        started (CountDownLatch. 1)
        cancelled (CountDownLatch. 1)
        script (agents/scripted task :team)
        plan (str (str/replace (tasks/resource "architect")
                               "(independent \"symbols\" \"operator\""
                               "(job \"symbols\" (data:vector \"digits\") (data:vector \"operator\")")
                  "\n(define wake-on (data:vector))"
                  "\n(define keep-all (allocation:watch (network [b]"
                  " (allocation:offer (data:vector \"digits\" \"arithmetic\" \"symbols\" \"interpreter\") "
                  ready " 30000))))"
                  "\n(define on-wake (network [events b]"
                  " (data:record :plan (allocation:offer (data:vector) (data:vector) 0)"
                  " :wake (data:vector) :then keep-all)))")
        seen (atom nil)
        invoke (fn [{:keys [id revision prompt] :as req}]
                 (case id
                   "architect" {:source plan}
                   "arithmetic" (do (when-not (.await started 25 TimeUnit/SECONDS)
                                      (throw (ex-info "No dependent" {})))
                                    (script req))
                   "symbols" (if (= revision 1)
                               (do (.countDown started)
                                   (try (.await cancelled 25 TimeUnit/SECONDS)
                                        (catch InterruptedException _ (.countDown cancelled)))
                                   {:source "(define operator (network [x] 999))"})
                               (do (reset! seen prompt) (script req)))
                   (script req)))
        {:keys [status events ledger]} (solve task invoke)
        typed #(filter (fn [e] (= % (:type e))) events)]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (zero? (.getCount cancelled)))
      (is (= "wake" (:outcome (first (typed :arrival)))))
      (is (= 3 (:idle (first (typed :admit)))))
      (is (= [["symbols" 1]] (mapv (juxt :id :revision) (typed :retire))))
      (is (= [2] (mapv :revision (filter #(= "symbols" (:id %)) (typed :checked)))))
      (is (some #(and (seq (:cancel %)) (seq (:withdrawn %))) ledger))
      (is (str/includes? @seen (get-in task [:ports "number" :source])))
      (is (not (str/includes? @seen (get-in task [:ports "number" :bad]))))
      (is (not (str/includes? (pr-str events) "(network [x] 999)")))
      (replay! task (saved "withdrawal" events) (saved "withdrawal-leases" ledger)))))

(deftest ordinary-team-is-unchanged
  (let [opts (assoc (dissoc *ctx* :allocation) :task tasks/fleet)
        {:keys [events status]} (engine/execute opts)
        replay (engine/execute (assoc opts :invoke (agents/playback events) :mode :replay))]
    (is (= :accepted status (:status replay)))
    (is (not-any? #(or (:allocated %) (= :arrival (:type %))) events))
    (is (nil? (main/compare-runs events (:events replay))))))

(deftest shared-http-team
  ;; The first architect loses its client. A separate solve uses the same
  ;; pool. Its first worker waits until a second worker has actually begun.
  (let [task tasks/assembly
        shared (pool/open 2)
        requests (atom [])
        prompts (atom {})
        identify (fn [body]
                   (let [text (get-in body [:messages 1 :content])
                         role (cond
                                (empty? @requests) "drop"
                                (str/includes? text "Write executable Lain source") "architect"
                                (str/includes? text "Repair this failed attempt") "repair"
                                (str/includes? text "Decode a digit") "digits"
                                (str/includes? text "Recognize the three") "symbols"
                                (str/includes? text "Implement the arithmetic") "arithmetic"
                                (str/includes? text "Compose the parser") "interpreter")]
                     (swap! requests conj role)
                     (swap! prompts assoc role text)
                     role))
        rule (str "\n(define wake-on (data:vector))"
                  "\n(define on-wake (allocation:watch (network [b]"
                  " (data:put (allocation:workers b"
                  " (if (= (data:get b :backjumps) 0)"
                  " (if (= (data:get b :unresolved) 1) (data:vector \"digits\")"
                  " (data:vector \"digits\" \"arithmetic\")) " ready ") 30000)"
                  " :feedback-first true))))")
        reply (fn [role]
                (if (= role "architect") (str (tasks/resource "architect") rule)
                  (let [port ({"digits" "number" "symbols" "operator" "arithmetic" "calculate"
                               "repair" "number" "interpreter" "interpret"} role)]
                    (tasks/scripted task {:owns [port]} (= role "repair")))))]
    (fixture/with-provider ["drop" "architect" "digits" "arithmetic" "symbols" "repair" "interpreter"]
      (fn [{:keys [ids endpoint started allow observe release peak running]}]
        (let [invoke (team/completions {:pool shared :endpoint endpoint :model "fixture" :timeout-ms 30000})
              first-solve (solve task invoke)
              id (get @ids "drop")
              coordinator (atom nil)
              sink (fn [{:keys [type id pass]}]
                     (when (and (= :admit type) (nil? @coordinator))
                       (reset! coordinator
                         (future
                           (let [began (started "digits")
                                 prior (running)
                                 released (release "drop")
                                 receipt (pool/confirm! shared (observe (get @ids "drop")))
                                 peer (started "arithmetic")]
                             (allow "digits")
                             [began prior released (:status receipt) peer]))))
                     (when (and (= type :joint) (= "operator-law" id) pass) (allow "repair")))]
          (is (= :stopped (:status first-solve)))
          (is (= :provider-unconfirmed (get-in first-solve [:metrics :reason])))
          (is (= ["drop"] @requests))
          (is (= #{id} (pool/unresolved shared)))
          (doseq [role ["architect" "arithmetic" "symbols" "interpreter"]] (allow role))
          (let [{:keys [status events ledger metrics]} (solve task invoke {:sink sink})
                admissions (filter #(= :admit (:type %)) events)]
            (is (= :accepted status))
            (when (= :accepted status)
              (is (= [true 2 true "released" true] @@coordinator))
              (is (= [1 0] (mapv #(get-in % [:provider :unresolved]) (take 2 admissions))))
              (is (= [["digits"] ["arithmetic"]] (mapv :admitted (take 2 admissions))))
              (is (some #(and (:consume %) (seq (:queued %)) (empty? (:admitted %))) admissions))
              (is (= (count (remove :consume admissions)) (count (filter :proposal ledger))))
              (is (= "wake" (:outcome (first (filter #(= :arrival (:type %)) events)))))
              (is (= [6 66 1 1 18 6] (mapv metrics [:calls :tokens :repairs :backjumps :checks :premises])))
              (is (= 2 @peak))
              (is (= 7 (count @requests) (count (set (vals @ids)))))
              (is (= 0 (running) (:outside (pool/snapshot (pool/session shared)))))
              (is (str/includes? (@prompts "architect") "allocation:watch"))
              (is (str/includes? (@prompts "repair") "returned 10, expected 9"))
              (is (not-any? #(.contains (trace/encode ledger) %) (vals @ids)))
              (let [graph (saved "shared-team" events)
                    leases (saved "shared-team-leases" ledger)]
                (replay! task graph leases)
                (is (= 7 (count @requests)))
                (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
                  (site/export! (io/file dir "shared-team.html")
                                [{:name "shared-team.jsonl" :events graph}
                                 {:name "shared-team-leases.jsonl" :events leases}])))))))
      {:identify identify :reply reply})))
