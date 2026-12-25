(ns tests.session-editor-test
  "Optional consumer of the same compiler session. No editor server is started."
  (:require [clojure.test :refer [deftest is]]
            [graph.lain-editor.runtime.session :as editor]
            [graph.lain-editor.server :as server]
            [lain-harness.model-io-session :as model]
            [observatory.controller :as controller]
            [observatory.engine :as engine]
            [observatory.isolate :as isolate]
            [observatory.tasks :as tasks]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]
            [search.live :as live]
            [tests.live-test :as fixture]))

(deftest open-with-a-view
  (let [owner (fixture/start)
        editors (atom {})
        owners (editor/owner-catalog editors)]
    (try
      (is (satisfies? session/OpenSession (model/compiler)))
      (let [before (fixture/requests owner 'swe:active)
            entry (editor/register-compiler-session! owners owner @fixture/program)]
        (editor/reopen! editors owners (assoc entry :pane "search"))
        (is (= 2 (count before)))
        (is (= before (fixture/requests owner 'swe:active)))
        (is (identical? (host/runtime-session owner) (get-in @editors ["search" :session])))
        (editor/close! editors)
        (is (= before (fixture/requests owner 'swe:active))))
      (finally (editor/close! editors) (editor/close! owners) (host/close! owner)))))

(deftest attach-to-an-executing-team
  (let [worker (isolate/open!)
        editors (atom {})
        registry (editor/owner-catalog editors)
        owner (atom nil)
        pane (atom nil)
        seen (atom [])
        status #(get-in (editor/conversation-status editors @pane) [:interfaces [:status "team"] :value])
        attach (fn [boundary]
                 (reset! owner boundary)
                 (let [s (host/current-session boundary)
                       text (get (session/source-files s) "graph.lain")
                       entry (editor/register-compiler-session! registry boundary text)]
                   (is (satisfies? session/OpenSession s))
                   (is (= :external (:ownership entry)))
                   (reset! pane (assoc entry :pane "team"))
                   (editor/reopen! editors registry @pane)
                   (swap! seen conj (status))
                   (fn []
                     (swap! seen conj (status))
                     (editor/close! editors)
                     (editor/close! registry)
                     (is (= :active (host/lifecycle boundary))))))
        observe (fn [event]
                  (case (:type event)
                    :reopen (do (editor/detach! editors registry @pane)
                                (is (empty? @editors))
                                (swap! seen conj :detached))
                    :recheck (do (editor/reopen! editors registry @pane)
                                 (is (identical? (host/runtime-session @owner)
                                                 (get-in @editors ["team" :session])))
                                 (swap! seen conj (status)))
                    nil))]
    (try
      (let [task (assoc tasks/assembly :relations [{:id "composed" :ports ["interpret"]
                                                    :cases [["(interpret 53 43 52)" 9]]}])
            r (engine/execute (assoc (controller/prepare) :worker worker :task task
                                     :trace? false :sink observe :attach-session! attach))]
        (is (= :accepted (:status r)))
        (is (nil? (get-in r [:metrics :observer-errors])))
        (is (= [:suspended :detached :suspended :completed] @seen))
        (is (empty? @registry))
        (is (= :closed (host/lifecycle @owner))))
      (finally (editor/close! editors) (editor/close! registry) (isolate/close! worker)))))

(deftest editor-follows-external-owner
  (let [owner (fixture/start)
        editors (atom {})
        owners (editor/owner-catalog editors)
        command #(server/command! editors %)
        run 'swe:active
        initial (host/current-session owner)
        [a b] (fixture/requests owner run)]
    (try
      (live/submit! owner run (assoc b :value true))
      (let [{:keys [sessionId generation runId ownership source]}
            (editor/register-compiler-session! owners owner (get (session/source-files initial) "seek.lain"))
            pane {:pane "search" :sessionId sessionId :generation generation}
            attach #(command (assoc pane :op "reopen-session"))
            status #(command (assoc pane :op "conversation-status"))
            detach #(command (assoc pane :op "detach-session"))]
        (is (= :external ownership))
        (is (= @fixture/program source))
        (is (= (str (:id (session/session-identity initial))) sessionId))
        (is (= (str (:run-id (session/session-identity initial))) runId))
        (is (= [sessionId] (mapv :sessionId (:sessions (command {:op "list-sessions"})))))
        (is (= runId (:runId (attach))))
        (is (identical? (host/runtime-session owner) (get-in @editors ["search" :session])))
        (is (= [a] (fixture/requests owner run)))
        (is (= 1 (get-in (status) [:interfaces [:waiting "proof"] :value])))
        (is (thrown? Exception (command (assoc pane :op "stop-session"))))
        (is (thrown? Exception (command (assoc pane :op "extend" :source "(define forged true)"))))
        (is (thrown? Exception (command (assoc pane :op "detach-session" :generation "stale"))))
        (let [steps #(get-in (status) [:interfaces [:steps "proof"] :value])
              before (steps)]
          (live/submit! owner run (assoc a :value "refuted"))
          (is (> (steps) before)))
        (is (= {:sessionId sessionId} (detach)))
        (is (empty? @editors))
        (is (= :active (host/lifecycle owner)))
        (live/submit! owner run (assoc (first (fixture/requests owner run)) :value true))
        (is (= runId (:runId (attach))))
        (is (= :completed (get-in (status) [:interfaces [:status "proof"] :value])))
        (is (= 0 (get-in (status) [:interfaces [:waiting "proof"] :value])))
        (editor/close! editors)
        (is (= :active (host/lifecycle owner))))
      (finally
        (editor/close! editors)
        (editor/close! owners)
        (host/close! owner)))))
