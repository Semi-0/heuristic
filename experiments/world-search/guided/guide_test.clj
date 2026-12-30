(ns guided.guide-test
  (:require [clojure.string :as str]
            [clojure.test :as t :refer [deftest is]]
            [guided.guide :as guide]
            [search.adapter :as search]
            [world.situations :as sit]))

(def library (delay (guide/prepare)))
(defn- open [text] (search/open-flow @library text))

(defn- finite [predicate]
  (open (str "(let-cell [x]
               (define ok " predicate ")
               (define guided-pick
                 (network [s] (guide:choose s (cell:reference x) (cell:reference ok)
                                             (data:vector \"Pick one\") (data:vector 10 20))))
               (flow:begin (initial-situation (world:current)) guided-pick))")))

(deftest supported-retry
  (let [prompts (atom [])
        reply (guide/scripted ["4" "2" "3"])
        transport (fn [req] (swap! prompts conj (:messages req)) (reply req))
        partial (guide/run (guide/example @library) transport {:max-calls 2})
        cursor (:cursor partial)
        [request] (search/requests cursor)
        result (guide/run cursor transport {})
        [answer] (get-in result [:cursor :machine :answers])
        [bikes trikes retry] (map #(get-in % [1 :content]) @prompts)]
    (is (= :call-limit (:status partial)))
    (is (= [4 2] (:proposals partial)))
    (is (= 1 (count (search/requests cursor))))
    (is (= :completed (:status result)))
    (is (= [3] (:proposals result)))
    (is (str/includes? bikes "How many bicycles?"))
    (is (every? #(str/includes? % "How many tricycles?") [trikes retry]))
    (is (str/includes? retry "rejected values: [2]"))
    (is (not (str/includes? retry "2 2,")))
    (is (not (re-find #"ticket|checkpoint|NodeId" (pr-str @prompts))))
    (is (= {:bicycles 4 :tricycles 3} (:value answer)))
    (is (= 3 (count (:observations answer))))
    (is (every? #(sit/current? (:situation answer) %) (:observations answer)))
    (is (= #{3 4} (set (vals (sit/assignments (:situation answer))))))
    (is (thrown? Exception (search/resume (:cursor result) (assoc request :value 3))))))

(deftest reply-boundary
  (let [blocked (guide/run (finite "(= x 20)") (guide/scripted ["0"]) {:max-calls 1})
        c (:cursor blocked)
        reply {:kind :reply :finish-reason "stop" :text "1"}]
    (is (= [10] (:proposals blocked)))
    (is (= 0 (:calls (guide/run c (guide/scripted []) {:max-steps 0}))))
    (doseq [bad [(assoc reply :text "0") (assoc reply :text "10")
                 (assoc reply :text "(tell x 20)") (assoc reply :text "1 and 2")
                 (assoc reply :finish-reason "length") (assoc reply :truncated? true)
                 (assoc reply :tool-calls [{}])]]
      (let [r (guide/run c (constantly bad) {})]
        (is (= :invalid-reply (:status r)))
        (is (= 1 (:calls r)))
        (is (identical? c (:cursor r)))))
    (let [r (guide/run c (fn [_] (throw (ex-info "provider unavailable" {}))) {})]
      (is (= :transport-error (:status r)))
      (is (identical? c (:cursor r))))
    (let [r (guide/run c (constantly reply) {})]
      (is (= [20] (:proposals r)))
      (is (= :completed (:status r))))))

(deftest stopping-is-not-exhaustion
  (let [limited (guide/run (finite "(= x 30)") (guide/scripted ["0" "1"]) {})
        unrelated (guide/run (finite "false") (guide/scripted ["0"]) {})
        other (open "(let-cell [x]
                     (define ask (network [s] (flow:await s (cell:reference x) flow:id)))
                     (flow:begin (initial-situation (world:current)) ask))")
        waiting (guide/run other (guide/scripted ["1"]) {})]
    (is (= :no-candidates (:status limited)))
    (is (= 2 (:calls limited)))
    (is (= :suspended (get-in limited [:cursor :machine :status])))
    (is (= :failed (:status unrelated)))
    (is (= 1 (:calls unrelated)))
    (is (= :suspended (:status waiting)))
    (is (zero? (:calls waiting)))))

(defn -main [& _]
  (let [{:keys [fail error]} (t/run-tests 'guided.guide-test)]
    (shutdown-agents)
    (when (pos? (+ fail error)) (System/exit 1))))
