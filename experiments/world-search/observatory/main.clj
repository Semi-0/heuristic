(ns observatory.main
  (:require [clojure.java.io :as io]
            [clojure.test :as test]
            [observatory.agents :as agents]
            [observatory.controller :as controller]
            [observatory.engine :as engine]
            [observatory.isolate :as isolate]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]))

(def dir (or (System/getenv "OBS_DIR") (str (System/getProperty "user.home") "/reports/lain-observatory")))

(defn- record [ctx mode task-id opts]
  (let [file (io/file dir (str (System/currentTimeMillis) "-" task-id "-" (name mode) ".jsonl"))
        follow (when-not (:benchmark opts) (site/follow! dir (.getName file)))
        result (trace/record! file
                  (fn [write-event]
                    (let [sink (fn [event] (write-event event) (when follow (follow event)))]
                      (engine/execute (merge ctx {:sink sink :mode mode :task (tasks/catalog task-id)} opts)))))]
    (prn (assoc (dissoc result :events) :file (.getPath file)))
    {:name (.getName file) :events (:events result)}))

(defn compare-runs [before after]
  (let [logical (fn [events]
                  (mapv (fn [e]
                          (cond-> (select-keys e [:type :id :revision :source :controller :waves :reason
                                                 :pass :checks :retained :op :schema :capacity :policy
                                                 :active :done :ready :blocked :admitted :slots :phase
                                                 :goal :winner :superseded :reused :queued :held :exhausted
                                                 :needs :obligations :check :involved :versions :pivot
                                                 :invalidated :deferred :artifact :attempt :cause :parked
                                                 :allocated :request :outcome :team :credits :idle :remaining
                                                 :withdrawn :wake-ms :provider :consume :disposition
                                                 :awaiting :stranded :unavailable :transport-loss
                                                 :allocation-version :repair-context :trials :strategy :resample
                                                 :turn :turns :authors :basis :learned :covered :coverage])
                            (:kind e) (assoc :kind (name (:kind e)))
                            (keyword? (:reason e)) (update :reason name)
                            (:support e) (assoc :support (mapv #(update % :status name) (:support e)))))
                        events))]
    (when-not (= (logical before) (logical after))
      (throw (ex-info "Computational replay diverged" {})))
    (println "Replay matched the recorded revisions, operations, repairs and checks.")))

(defn- run-command [mode arg ctx]
  (case mode
    "demo" (mapv #(record ctx :team % {})
                 (if arg (if (tasks/catalog arg) [arg] (throw (ex-info "Unknown problem" {})))
                   ["expression" "fleet" "synthesis" "policy"]))
    "bench" (let [n (if arg (parse-long arg) 1)]
              (when-not (and n (pos? n)) (throw (ex-info "Expected a positive sample count" {})))
              ;; Warm compiler, verifier and worker before collecting any arm.
              (engine/execute (assoc ctx :task tasks/expression))
              (vec (for [_ (range n)
                         arm [:direct :solo :team :untraced]]
                     (record ctx arm "expression" {:benchmark true :trace? (not= :untraced arm)}))))
    "live" (let [task (or arg "expression")]
             (when-not (tasks/catalog task) (throw (ex-info "Unknown problem" {})))
             [(record ctx :live task {:invoke (agents/live)})])
    "replay" (let [events (trace/read-events arg)
                   task-id (some (fn [[k v]] (when (= (:title v) (:title (first events))) k)) tasks/catalog)]
               (when-not (and task-id (= :accepted (:type (last events))))
                 (throw (ex-info "Expected a complete accepted run of a known task" {})))
               (let [run (record ctx :replay task-id {:invoke (agents/playback events)})]
                 (compare-runs events (:events run))
                 [run]))))

(defn- dispatch [mode arg]
  (case mode
    "serve" (site/serve! dir (or (some-> arg parse-long) 8742))
    "serve-views" (site/-main arg (or (System/getenv "OBS_PORT") "8742"))
    "export" (site/export! (or arg (str dir "/index.html")) (site/catalog dir))
    "test" (do (require 'observatory.test)
               (test/successful? (test/run-tests 'observatory.test)))
    "test-coverage" (do (require 'observatory.coverage-test)
                        (test/successful? (test/run-tests 'observatory.coverage-test)))
    "test-pending" (do (require 'observatory.pending-test)
                       (test/successful? (test/run-tests 'observatory.pending-test)))
    "test-outcomes" (do (require 'observatory.outcome-test)
                        (test/successful? (test/run-tests 'observatory.outcome-test)))
    "test-recovery" (do (require 'observatory.recovery-test)
                        (test/successful? (test/run-tests 'observatory.recovery-test)))
    "test-loss" (do (require 'observatory.loss-test)
                    (test/successful? (test/run-tests 'observatory.loss-test)))
    "test-allocated-team" (do (require 'observatory.allocated-team-test)
                              (test/successful? (test/run-tests 'observatory.allocated-team-test)))
    "test-allocation" (do (require 'observatory.allocation-test 'observatory.allocation-remote-test)
                          (test/successful? (test/run-tests 'observatory.allocation-test
                                                            'observatory.allocation-remote-test)))
    "test-sessions" (do (require 'tests.live-test 'tests.session-worker-test)
                        (test/successful? (test/run-tests 'tests.live-test 'tests.session-worker-test)))
    "test-editor" (do (require 'tests.session-editor-test)
                      (test/successful? (test/run-tests 'tests.session-editor-test)))
    ("demo" "live" "replay" "bench")
    (let [p (isolate/open!)]
      (try
        (let [runs (run-command mode arg (assoc (controller/prepare) :worker p))
              path (str dir "/" mode ".html")]
          (site/export! path runs)
          (println path)
          (every? #(= :accepted (:type (last (:events %)))) runs))
        (finally (isolate/close! p))))
    (throw (ex-info "Use demo [TASK], test, test-allocation, test-allocated-team, test-loss, test-recovery, test-outcomes, test-pending, test-coverage, test-sessions, test-editor, replay FILE, live [TASK], bench [N], serve [PORT], serve-views SNAPSHOT.edn or export [PATH]" {}))))

(defn -main [& [mode arg]]
  (let [ok (try (dispatch (or mode "demo") arg) (finally (shutdown-agents)))]
    (when (false? ok) (System/exit 1))))
