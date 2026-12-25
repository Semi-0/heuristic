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
                                                 :invalidated :deferred :artifact :attempt :cause :parked])
                            (:kind e) (assoc :kind (name (:kind e)))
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
    "export" (site/export! (or arg (str dir "/index.html")) (site/catalog dir))
    "test" (do (require 'observatory.test)
               (test/successful? (test/run-tests 'observatory.test)))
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
    (throw (ex-info "Use demo [TASK], test, test-sessions, test-editor, replay FILE, live [TASK], bench [N], serve [PORT] or export [PATH]" {}))))

(defn -main [& [mode arg]]
  (let [ok (try (dispatch (or mode "demo") arg) (finally (shutdown-agents)))]
    (when (false? ok) (System/exit 1))))
