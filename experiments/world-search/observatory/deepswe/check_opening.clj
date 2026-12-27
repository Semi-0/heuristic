;; Feed receipts to real OpenSessions. No solver, model or benchmark fixtures.
(require '[observatory.controller :as controller] '[world.primitives :as world]
         '[search.live :as live] '[search.adapter :as search] '[search.flow :as flow]
         '[propagators.compiler-2.session.host :as host])
(def compiled
  (reduce world/library (live/install (controller/compiler))
    ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
     "observatory/workspaces.lain" "observatory/portfolio_runner.lain"
     "observatory/foreground.lain" "observatory/deepswe/foreground.lain"]))
(def run 'portfolio:active)
(defn current [owner] (live/state owner run))
(defn waiting [owner role]
  (let [cursor (current owner)
        requests (for [r (search/requests cursor)
                       :let [target (get-in cursor [:machine :waiting (:ticket r) :state :request :target])]
                       :when (= role (:id target))]
                   [r (:instruction target)])]
    (assert (= 1 (count requests)) role)
    (first requests)))
(defn reply [owner op role value]
  (let [[request instruction] (waiting owner role)]
    (assert (= op (:op instruction)) [op instruction])
    (live/submit! owner run (assoc request :value value))))
(defn stale? [owner old]
  (try (flow/validate-receipt (:machine (current owner)) (assoc old :value "left")) false
       (catch clojure.lang.ExceptionInfo e (boolean (re-find #"stale" (.getMessage e))))))
(defn test-case [name expected f]
  (let [owner (live/open! compiled)]
    (try
      (f owner)
      (let [cursor (current owner)]
        (assert (empty? (search/requests cursor)))
        (assert (= expected (get-in cursor [:machine :status])))
        (println name expected "receipts" (:version cursor)) (flush))
      (finally (host/close! owner)))))
(defn open-team [owner n]
  (reply owner "base" "collector" true)
  (reply owner "split" "collector" "dialogue")
  (let [[first-order task] (waiting owner "order")]
    (assert (= [["left"] "explore"] ((juxt :ready :purpose) task)))
    (reply owner "order" "order" 1)
    (let [[second-order advice] (waiting owner "order")
          listen (first (waiting owner "inference"))]
      (assert (not= (:ticket first-order) (:ticket second-order)))
      (assert (stale? owner first-order))
      (assert (= [["architect"] "author"] ((juxt :ready :purpose) advice)))
      (reply owner "order" "order" n)
      (assert (= listen (first (waiting owner "inference")))))))
(defn submit [owner role digest]
  (reply owner "arrival" "inference" role)
  (reply owner "intent" role "submit")
  (reply owner "snapshot" role digest))
(defn accept [owner role]
  (reply owner "check" role true)
  (reply owner "retain" role true)
  (reply owner "publish" role true))
(let [bad (apply str (repeat 64 "a")) good (apply str (repeat 64 "b"))]
  (try
    (test-case "bad-base" :failed #(reply % "base" "collector" false))
    (test-case "no-advice" :completed
      (fn [o] (open-team o 0) (submit o "left" good) (accept o "left")))
    (test-case "early-proof" :completed
      (fn [o] (open-team o 1) (submit o "left" good)
        (let [pending (first (waiting o "inference"))]
          (accept o "left")
          (assert (stale? o pending)))))
    (test-case "revision-refused" :completed
      (fn [o]
        (open-team o 1)
        (reply o "arrival" "inference" "architect")
        (let [pending (first (waiting o "inference"))]
          (assert (= "revision" (:purpose (second (waiting o "order")))))
          (reply o "order" "order" -1)
          (assert (= "author" (:purpose (second (waiting o "order")))))
          (reply o "order" "order" 0)
          (assert (= pending (first (waiting o "inference")))))
        (submit o "left" bad)
        (reply o "check" "left" false)
        (assert (= [bad 1] ((juxt :digest :supports) (second (waiting o "left")))))
        (reply o "refuted" "left" true)
        (assert (= "repair" (:purpose (second (waiting o "order")))))
        (reply o "order" "order" 1)
        (submit o "right" bad)
        (reply o "pruned" "right" true)
        (reply o "order" "order" 1)
        (submit o "right" good)
        (accept o "right")))
    (finally (shutdown-agents))))
