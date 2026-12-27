;; Resolve both portfolios in fresh sessions, without any inference or tools.
(require '[clojure.data.json :as json] '[observatory.swe.bridge :as bridge]
         '[observatory.controller :as controller] '[world.primitives :as world]
         '[search.live :as live] '[search.adapter :as search]
         '[propagators.compiler-2.session.host :as host])
(def modules (get-in (json/read-str (slurp (first *command-line-args*)))
                     ["settings" "assembly" "program"]))
(doseq [[invalid reason]
        [[[] "Invalid installed portfolio"]
         [[(first modules) (first modules)] "Invalid installed portfolio"]
         [[["observatory/../other.lain" ""]] "Invalid portfolio module"]
         [[[(ffirst modules) "stale"]] "Portfolio module changed"]]]
  (assert (try (#'bridge/application nil (json/write-str invalid)) false
               (catch clojure.lang.ExceptionInfo e (= reason (.getMessage e))))))
(def shared
  (reduce world/library (live/install (controller/compiler))
    ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
     "observatory/workspaces.lain" "observatory/portfolio_runner.lain"]))
(def run 'portfolio:active)
(defn port [owner op]
  (let [cursor (live/state owner run)
        [r & more] (search/requests cursor)
        instruction (get-in cursor [:machine :waiting (:ticket r) :state :request :target :instruction])]
    (assert (and (empty? more) (= op (:op instruction))) [op instruction])
    [r instruction]))
(doseq [[selection first-role purpose]
        [[nil "architect" "author"] [(json/write-str modules) "left" "explore"]]]
  (let [owner (live/open! (#'bridge/application shared selection))]
    (try
      (doseq [[op value] [["base" true] ["split" "dialogue"]]]
        (live/submit! owner run (assoc (first (port owner op)) :value value)))
      (let [[_ order] (port owner "order")]
        (assert (= [[first-role] purpose] ((juxt :ready :purpose) order)) order)
        (println first-role purpose))
      (finally (host/close! owner)))))
(shutdown-agents)
