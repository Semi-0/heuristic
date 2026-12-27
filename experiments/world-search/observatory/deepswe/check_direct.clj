;; Feed exactly one receipt at a time into the installed application.
;; A rejected edit must preserve the initial subset. An accepted edit may expand it.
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
      reply (fn [role op v & [fields]]
              (let [cursor (state)
                    [r & more] (search/requests cursor)
                    target (get-in cursor [:machine :waiting (:ticket r) :state :request :target])
                    task (:instruction target)]
                (assert (and (empty? more) (= role (:id target)) (= op (:op task))
                             (every? (fn [[k expected]] (= expected (get task k))) fields))
                        [role op fields target])
                (live/submit! owner run (assoc r :value v))))
      crew ["left" "right" "tool" "late"]]
  (try
    (reply "collector" "base" true)
    (reply "collector" "split" "dialogue")
    (reply "order" "order" 1 {:purpose "author" :ready ["architect"]})
    (reply "inference" "arrival" "architect")
    (reply "architect" "opening" "c" {:type "selection" :choices (conj crew "architect")})
    (reply "tool" "shell" 0 {:readers ["tool"]})
    (doseq [outcome [-1 1]]
      (reply "order" "order" 1 {:purpose "followup" :ready ["tool"]})
      (reply "inference" "arrival" "tool")
      (reply "tool" "intent" "revise")
      (reply "order" "order" outcome {:purpose "revision" :author "tool" :ready crew}))
    (reply "inference" "arrival" "late")
    (reply "late" "intent" "inspect")
    (reply "late" "shell" 0 {:readers ["late"]})
    (reply "order" "order" 1 {:purpose "followup" :ready ["late" "left" "right" "tool"]})
    (reply "inference" "arrival" "right")
    (reply "right" "intent" "submit")
    (reply "right" "snapshot" (apply str (repeat 64 "b")))
    (reply "right" "check" true)
    (reply "right" "retain" true)
    (reply "right" "publish" true)
    (let [cursor (state)]
      (assert (empty? (search/requests cursor)))
      (assert (= :completed (get-in cursor [:machine :status])))
      (println "Tool kept after rejection, Late and Right enabled after acceptance"))
    (finally (host/close! owner) (shutdown-agents))))
