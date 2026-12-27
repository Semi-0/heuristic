;; Validate actual readiness and TTMS proof from the installed application.
;; Counts are scripted here. check_adaptive_session checks the real allocator.
(require '[clojure.data.json :as json] '[observatory.swe.bridge :as bridge]
         '[observatory.controller :as controller] '[world.primitives :as world]
         '[search.live :as live] '[search.adapter :as search]
         '[propagators.compiler-2.session.host :as host])
(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      modules (json/write-str (get-in config [:assembly :program]))
      shared (reduce world/library (live/install (controller/compiler))
               ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
                "observatory/workspaces.lain" "observatory/portfolio_runner.lain"])
      owner (live/open! (#'bridge/application shared modules))
      run 'portfolio:active
      state #(live/state owner run)
      reply (fn [role op v]
              (let [cursor (state)
                    [[r task] & more]
                    (for [r (search/requests cursor)
                          :let [target (get-in cursor [:machine :waiting (:ticket r) :state :request :target])]
                          :when (= role (:id target))]
                      [r (:instruction target)])]
                (assert (and (empty? more) (= op (:op task))) [role op task])
                (live/submit! owner run (assoc r :value v))
                task))
      order (fn [why n ready]
              (let [request (reply "order" "order" n)]
                (assert (= [why ready] ((juxt :purpose :ready) request)) request)
                (println why ready n)))
      crew ["left" "right" "tool" "late"]]
  (try
    (reply "collector" "base" true)
    (reply "collector" "split" "dialogue")
    (order "explore" 1 crew)
    (order "author" 1 ["architect"])
    (reply "inference" "arrival" "architect")
    (order "revision" -1 crew)
    (order "author" 0 ["architect"])
    (reply "inference" "arrival" "left")
    (reply "left" "intent" "invalid")
    (order "followup" 2 crew)
    (reply "inference" "arrival" "right")
    (reply "right" "intent" "submit")
    (reply "right" "snapshot" (apply str (repeat 64 "b")))
    (reply "right" "check" true)
    (reply "right" "retain" true)
    (reply "right" "publish" true)
    (let [cursor (state)]
      (assert (empty? (search/requests cursor)))
      (assert (= :completed (get-in cursor [:machine :status])))
      (println "Reassigned peer completed while first worker had a pending request"))
    (finally (host/close! owner) (shutdown-agents))))
