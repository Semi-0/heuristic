(ns observatory.recovery-test
  "The same authored allocation network across different DDB recoveries."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [clojure.test :refer [deftest is use-fixtures]]
            [observatory.agents :as agents]
            [observatory.allocated-team :as team]
            [observatory.allocated-team-test :as harness]
            [observatory.allocation :as allocation]
            [observatory.allocation-pool :as pool]
            [observatory.allocation-remote-test :as fixture]
            [observatory.isolate :as isolate]
            [observatory.main :as main]
            [observatory.site :as site]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]))

(use-fixtures :once harness/with-team)

(def policy (tasks/resource "recovery"))

(defn- sample [ready running]
  {:version 1 :source (str "(define accepted (data:vector))\n" policy)
   :origin [{:remaining 23 :capacity 3}]
   :observations {:remaining 20 :capacity 3
                  :roster {:authors ["left" "right" "other"] :goals ["goal" "goal" "other"]
                           :ready ready :running running :withdrawn [] :done []
                           :reopened ["left" "right"] :displaced ["left"]
                           :repair (filterv #{"left" "right"} ready)}}})

(deftest eligible-orders-and-retention
  (let [ctx harness/*ctx*
        query #(isolate/query! (:worker ctx) %)
        propose #(allocation/proposal! (get-in ctx [:allocation :prepared]) query %)
        both (propose (sample ["right" "other" "left"] []))
        survivor (propose (sample ["right" "other"] []))
        busy (propose (sample ["right" "other"] ["left"]))
        repeat (propose (sample ["right" "other"] []))]
    (is (not-any? :error [both survivor busy repeat]) (pr-str (map :error [both survivor busy repeat])))
    (is (= [["left"] ["right"]] (:trials both)))
    (is (= ["left" "other"] (get-in both [:plan :credits])))
    (is (= [["right"] []] (:trials survivor)))
    (is (= ["right" "other"] (get-in survivor [:plan :credits])))
    (is (= ["other"] (get-in busy [:plan :credits])))
    (is (every? :resample [both survivor busy repeat]))
    (is (every? :reused [survivor busy repeat]))
    (is (= [:load] (mapv :op (:retained both))))
    (is (= [:load :rewrite] (mapv :op (:retained survivor))))
    (is (= (select-keys survivor [:trials :retained :plan]) (select-keys repeat [:trials :retained :plan])))
    (when (:retained survivor)
      ;; A new author replays the source history with another producer.
      ;; Tells from the original measurement cannot follow the winner.
      (let [measured (query {:prior (:retained survivor)
                             :plan "(define accepted (data:get
                                       (strategy:trial strategy:prior \"offer-repair\" \"new-author\")
                                       :value))"})]
        (is (= {:include [] :exclude ["new-author"]} (:plan measured)))))))

(defn- typed [events kind] (filter #(= kind (:type %)) events))

(def assembly-plan
  (str (str/replace (tasks/resource "architect")
         "(independent \"digits\" \"number\" \"Decode a digit from its ASCII code.\")"
         "(compete \"digits\"
            (independent \"ascii\" \"number\" \"Decode a digit directly.\")
            (independent \"offset\" \"number\" \"Use the digit offset.\"))")
       "\n" policy))

(deftest joint-failure-followed-by-disconnect
  (let [task tasks/assembly
        shared (pool/open 3)
        prompts (atom {})
        identify (fn [body]
                   (let [text (get-in body [:messages 1 :content])
                         role (cond
                                (str/includes? text "Write executable Lain source") "architect"
                                (str/includes? text "Use the digit offset.") "offset"
                                (str/includes? text "Repair this failed attempt") "drop"
                                (str/includes? text "Decode a digit directly.") "ascii"
                                (str/includes? text "Recognize the three") "symbols"
                                (str/includes? text "Implement the arithmetic") "arithmetic"
                                (str/includes? text "Compose the parser") "interpreter")]
                     (swap! prompts update role (fnil conj []) text)
                     role))
        reply (fn [role]
                (if (= role "architect") assembly-plan
                  (let [port ({"ascii" "number" "offset" "number" "symbols" "operator"
                               "arithmetic" "calculate" "interpreter" "interpret"} role)]
                    (tasks/scripted task {:owns [port]} (= role "offset")))))]
    (fixture/with-provider ["architect" "ascii" "offset" "symbols" "arithmetic" "interpreter" "drop"]
      (fn [{:keys [endpoint peak allow started ids release observe running]}]
        (doseq [role ["architect" "ascii" "arithmetic" "interpreter"]] (allow role))
        (let [invoke (team/completions {:pool shared :endpoint endpoint :model "fixture" :timeout-ms 60000})
              peers (atom nil)
              sink (fn [{:keys [type id pass]}]
                     (when (and (= :dispatch type) (= id "offset"))
                       (reset! peers (future
                                       (let [began (started "offset") active (running)]
                                         (allow "symbols")
                                         [began active]))))
                     (when (and (= :joint type) (= id "operator-law") pass) (allow "offset")))
              {:keys [status metrics events ledger]} (harness/solve task invoke {:sink sink})
              decisions (filterv :trials events)
              jump (first (typed events :reopen))
              id (@ids "drop")]
          (is (= :accepted status))
          (when (= :accepted status)
            (is (= [true 3] @@peers))
            (is (= 3 @peak))
            (is (= [7 66 1 1 18 [4 -9 72 13] 17 1]
                   (mapv metrics [:calls :tokens :backjumps :provider-losses :checks :held :remaining :awaiting-release])))
            (is (= ["arithmetic"] (:retained jump)))
            (is (= [["decode-and-add" false] ["operator-law" true] ["decode-and-add" true]]
                   (mapv (juxt :id :pass) (typed events :joint))))
            (is (= ["ascii" "offset"] (mapv :winner (typed events :promote))))
            (is (= ["ascii"] (mapv :id (typed events :unavailable))))
            (is (= [[["ascii"] ["offset"]] [["offset"] []]] (mapv :trials decisions)))
            (is (= [["ascii"] ["offset"]] (mapv :admitted decisions)))
            (is (every? :resample (typed events :admit)))
            (is (= (:allocation-ms metrics) (reduce + (map :callback-ms (typed events :admit)))))
            (is (= [["load"] ["load" "rewrite"]] (mapv #(mapv :op (:strategy %)) decisions)))
            (is (= {:pivot "digits" :displaced ["ascii"] :reopened ["ascii" "offset"]
                    :participants ["ascii" "arithmetic"] :retained ["arithmetic"]}
                   (:repair-context (last decisions))))
            (is (= ["ascii"] (:awaiting (last decisions))))
            (is (= ["symbols"] (:active (last decisions))))
            (is (= {"architect" 1 "ascii" 2 "arithmetic" 1 "symbols" 1 "offset" 1 "interpreter" 1}
                   (frequencies (map :id (typed events :dispatch)))))
            (let [text (first (@prompts "offset"))]
              (is (str/includes? text "implementation from ascii"))
              (is (str/includes? text "ascii is unavailable"))
              (is (str/includes? text "returned 10, expected 9"))
              (is (str/includes? text (get-in task [:ports "calculate" :source])))
              (is (not (str/includes? text "(interpret 57 45 53)")))
              (is (not (str/includes? (first (@prompts "drop")) "Failed check for offset"))))
            (is (= #{id} (pool/unresolved shared)))
            (is (= 1 (running)))
            (is (release "drop"))
            (is (= "released" (:status (pool/report! shared (observe id)))))
            (is (empty? (pool/unresolved shared)))
            (is (not (re-find #"ascii|offset|offer-repair|calculate" (trace/encode ledger))))
            (is (not-any? #(.contains (trace/encode events) %) (vals @ids)))
            (let [graph (harness/saved "recovery" events)
                  leases (harness/saved "recovery-leases" ledger)]
              (harness/replay! task graph leases)
              (is (= 7 (reduce + (map count (vals @prompts)))))
              (doseq [field [:strategy :trials :repair-context]]
                (is (thrown? Exception (main/compare-runs graph (assoc-in graph [(:seq (last decisions)) field] nil)))))
              (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
                (site/export! (io/file dir "recovery.html")
                              [{:name "recovery.jsonl" :events graph}
                               {:name "recovery-leases.jsonl" :events leases}]))))))
      {:identify identify :reply reply})))

(deftest same-policy-keeps-available-producer
  (let [task (-> tasks/fleet
                 (assoc-in [:ports "bikes" :bad] "(define bikes (network [n w] 4))")
                 (update-in [:ports "trikes"] dissoc :bad)
                 (assoc :relations [{:id "vehicle-count" :ports ["bikes" "trikes"]
                                     :cases [["(+ (bikes 5 12) (trikes 5 12))" 5]]}]))
        plan (str "(define a (job \"first\" (data:vector) (data:vector \"bikes\") \"Infer missing wheels.\"))
                   (define b (job \"second\" (data:vector) (data:vector \"bikes\") \"Count extras.\"))
                   (define c (job \"third\" (data:vector) (data:vector \"trikes\") \"Use a baseline.\"))
                   (define accepted (all-goals (compete \"bicycles\" a b) c))\n" policy)
        script (agents/scripted task :team)
        invoke (fn [req] (if (:job req) (script req) {:source plan}))
        {:keys [status events ledger metrics]} (harness/solve task invoke)
        choices (filter :trials events)]
    (is (= :accepted status))
    (when (= :accepted status)
      (is (= [[7 17] 4 1 1] (mapv metrics [:held :calls :backjumps :repairs])))
      (is (= [false true] (mapv :pass (typed events :joint))))
      (is (= [["first"] ["second"]] (:trials (first choices))))
      (is (= ["first" "first"] (mapv :winner (typed events :promote))))
      (is (= ["third"] (get-in (first choices) [:repair-context :retained])))
      (is (= {"architect" 1 "first" 2 "third" 1} (frequencies (map :id (typed events :dispatch)))))
      (harness/replay! task (harness/saved "vehicles" events) (harness/saved "vehicle-leases" ledger)))))
