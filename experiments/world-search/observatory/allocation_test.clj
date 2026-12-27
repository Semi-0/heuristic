(ns observatory.allocation-test
  (:require [clojure.java.io :as io]
            [clojure.test :refer [deftest is]]
            [observatory.allocation :as a]
            [observatory.allocation-runtime :as runtime]
            [observatory.allocation-trace :as public]
            [observatory.controller :as controller]
            [observatory.isolate :as isolate]
            [observatory.site :as site]
            [observatory.swe.programs :as programs]
            [observatory.trace :as trace]
            [propagators.compiler-2.session.host :as host]
            [search.adapter :as search]
            [search.live :as live]
            [world.primitives :as world])
  (:import [java.util.concurrent CountDownLatch TimeUnit]))

(def prepared (delay (a/prepare (search/prepare))))

(def board {:roles ["propose" "inspect" "derive"] :capacity 2 :version 7
            :ready ["propose" "inspect" "derive"] :protected [] :remaining 5
            :busy [{:role "propose" :request "old"} {:role "inspect" :request "sibling"}]
            :draining [] :withdrawn [] :unconfirmed [] :sealed false})

(defn offer [team credits]
  {:version 7 :plan {:team team :credits credits :wake-ms 500}})

(deftest last-grant-leaves-running-requests-reviewable
  (let [p @prepared
        see (fn [b] ((:observe p) {:board b :ready ["derive"] :protected []
                                   :withdrawn [] :queued-count 0}))
        prior (assoc board :remaining 0)
        seen (see prior)
        plan (assoc (offer ["inspect" "derive"] ["derive" "derive" "inspect"])
                    :version (:version seen))
        revised (a/decide p seen plan)
        changed (:board revised)
        kept ((:arrive p) {:board changed :request "sibling"})
        waiting (see (:board kept))
        retired ((:arrive p) {:board waiting :request "old"})]
    (is (false? (:exhausted seen)))
    (is (= ["scheduled" [] ["old"] [] []]
           ((juxt :status :issued :cancel :waiting :credits) revised)))
    (is (zero? (:remaining changed)))
    (is (empty? (get-in changed [:offer :credits])))
    (is (false? (:exhausted (see changed))))
    (is (= "accepted" (:status kept)))
    (is (true? (:exhausted waiting)))
    (is (= ["old"] (:draining waiting)))
    (is (= "retired" (:status retired)))
    (is (true? (:exhausted (see (:board retired)))))
    (is (false? (:exhausted (see (assoc (:board retired) :remaining 1)))))
    (is (empty? (get-in retired [:board :busy])))
    (is (zero? (get-in retired [:board :remaining])))))

(deftest wait-for-release
  (let [proposal (offer ["inspect" "derive"] ["derive" "inspect"])
        decide #(a/decide @prepared %1 %2)
        selected (decide board proposal)
        draining (assoc board :draining (:draining selected))
        retired (a/finish @prepared draining "old")
        free (:board retired)
        replacement (decide free (assoc proposal :version 8))
        next-board (update free :busy conj {:role "derive" :request "next"})]
    (is (= [[] ["old"] ["derive"]] ((juxt :start :cancel :waiting) selected)))
    (is (= [[] []] ((juxt :start :cancel) (decide draining proposal))))
    (is (= "retired" (:status retired)))
    (is (= ["sibling"] (mapv :request (:busy free))))
    (is (= {:status "stale"} (decide free proposal)))
    (is (= ["derive"] (:start replacement)))
    (is (= {:status "stale" :board next-board} (a/finish @prepared next-board "old")))
    (is (= "accepted" (:status (a/finish @prepared next-board "sibling"))))
    (is (empty? (:cancel (decide (assoc board :protected ["propose"]) proposal))))))

(deftest budget-and-shape
  (let [free (assoc board :busy [] :capacity 8 :remaining 2)
        order ["propose" "inspect" "derive"]
        plan (offer order ["inspect" "inspect" "derive"])
        result (a/decide @prepared free plan)]
    (is (= [["inspect"] 7 ["inspect" "inspect"]] ((juxt :start :idle :credits) result)))
    (is (empty? (:start (a/decide @prepared (assoc free :remaining 0) plan))))
    (is (= ["derive"] (:start (a/decide @prepared free (offer order ["derive"])))))
    (doseq [bad [(offer ["unknown"] []) (offer ["derive" "derive"] [])
                 (offer [] ["derive"]) (assoc-in plan [:plan :credits] ["inspect" 9])
                 (assoc-in plan [:plan :wake-ms] -1) (assoc-in plan [:plan :proof] true)
                 {:version 7 :plan nil}]]
      (is (= {:status "invalid"} (a/decide @prepared board bad))))))

(deftest agenda-is-bounded-advice
  (let [task {:id "input" :brief "Read" :needs [] :worker "inspect"}
        next-task (assoc task :id "result" :needs ["input"])
        view {:tasks [task next-task] :reported [] :open ["input"]}
        base (:plan (offer ["inspect"] ["inspect"]))
        attempt (fn [value]
                  (a/proposal! {:author ""} (constantly {:plan (assoc base :agenda value)})
                               {:version 7 :source "plan" :observations {:roster {:authors ["inspect"]}}}))]
    (is (= {:version 7 :plan base :agenda view} (attempt view)))
    (let [split (assoc-in view [:tasks 0 :parent] "result")]
      (is (= split (:agenda (attempt split))))
      (doseq [bad [(assoc-in split [:tasks 0 :parent] "unknown")
                   (assoc-in split [:tasks 0 :parent] "input")
                   (assoc-in split [:tasks 1 :needs] [])]]
        (is (= {:version 7 :error "Invalid task description"} (attempt bad)))))
    (doseq [bad [(assoc view :open ["missing"]) (assoc view :reported ["input"])
                 (assoc view :proof true) (assoc view :tasks [task task])
                 (assoc view :tasks [next-task task])
                 (assoc-in view [:tasks 1 :worker] "other")
                 (assoc-in view [:tasks 1 :brief] (apply str (repeat 513 "x")))
                 (assoc-in view [:tasks 0 :owns] (vec (repeat 128 (apply str (repeat 100 "x")))))]]
      (is (= {:version 7 :error "Invalid task description"} (attempt bad))))))

(deftest revise-in-isolation
  (let [pool (isolate/pool 1 8)
        text (slurp (io/resource "observatory/fixtures/allocate.lain"))
        initial {:remaining 8 :progress 0 :waiting 0 :uncertain 1}
        more (assoc initial :uncertain 3)
        pressure (assoc more :waiting 1)
        progress (assoc more :progress 1)
        call (fn [history observations]
               (a/propose! @prepared pool {:source text :origin history :version 7
                                           :observations observations}))]
    (try
      (let [start (call nil initial)
            expand (call [initial] more)
            shrink (call [initial more] pressure)
            shift (call [initial more pressure] progress)
            rest (call [initial more pressure progress] (assoc progress :remaining 0))
            rebuilt (call [initial more] pressure)]
        (is (= ["propose" "inspect"] (get-in start [:plan :team])) (str start))
        (is (= ["propose" "inspect" "derive"] (get-in expand [:plan :team])) (str expand))
        (let [wide (assoc board :busy [] :capacity 8 :remaining 8)]
          (is (= [3 5] ((juxt (comp count :issued) :idle) (a/decide @prepared wide expand))))
          (is (= [1 7] ((juxt (comp count :issued) :idle) (a/decide @prepared wide shrink))))
          (is (= [0 8] ((juxt (comp count :issued) :idle) (a/decide @prepared wide rest)))))
        (is (= [:load] (mapv :op (:retained expand))))
        (is (= [:load :rewrite] (mapv :op (:retained shrink))))
        (is (= ["propose"] (get-in shrink [:plan :team])) (str shrink))
        (is (= ["inspect"] (get-in shift [:plan :team])))
        (is (= [] (get-in rest [:plan :team])))
        (is (:reused shrink))
        (is (false? (:reused rebuilt)))
        (is (= (select-keys shrink [:retained :plan]) (select-keys rebuilt [:retained :plan])))
        (is (= ["sibling"] (:cancel (a/decide @prepared board shrink))))
        (is (string? (:error (a/propose! @prepared pool {:source "(define accepted 0)" :version 7})))))
      (finally (isolate/shutdown! pool)))))

(deftest finite-credits-survive-delayed-cancellation
  (let [p @prepared
        keep (offer ["inspect" "derive"] ["derive" "inspect" "derive"])
        reserved (a/decide p (assoc board :remaining 3) keep)
        draining (:board reserved)
        done (:board (a/finish p draining "old"))
        first-wave (a/continue-turns p done)
        old-request (-> first-wave :issued first :request)
        observed (:board (a/finish p (:board first-wave) old-request))
        ready (update observed :ready conj "derive")
        second-wave (a/continue-turns p ready)
        final-board (:board second-wave)
        duplicate (a/finish p final-board old-request)]
    (is (= ["old"] (:draining draining)))
    (is (= 3 (:remaining draining)))
    (is (= {:status "stale"} (a/decide p draining keep)))
    (is (= [] (:start (a/continue-turns p draining))))
    (is (= ["derive"] (:start first-wave)))
    (is (= ["inspect" "derive"] (get-in first-wave [:board :offer :credits])))
    (is (= [] (:start (a/continue-turns p observed))))
    (is (= ["derive"] (:start second-wave)))
    (is (= 1 (:remaining final-board)))
    (is (= ["inspect"] (get-in final-board [:offer :credits])))
    (is (not= old-request (-> second-wave :issued first :request)))
    (is (= {:status "stale" :board final-board} duplicate))
    (is (= ["inspect" "derive"] (mapv :role (:busy final-board))))))

(defn await-signal [^CountDownLatch signal]
  (.await signal 10 TimeUnit/SECONDS))

(defn check-replay [events]
  (let [p @prepared
        fields (mapv #(dissoc % :views :ms :seq) events)
        text (trace/encode fields)
        dir (System/getenv "OBS_ALLOCATION_DIR")]
    (is (not (re-find #"private|propose|inspect|derive|search-team|secret" text)))
    (is (= ["W1" "W2" "W3"] (:roles (first fields))))
    (is (= 2 (:remaining (public/replay p events))))
    (is (thrown-with-msg? Exception #"diverged"
                          (public/replay p (assoc-in events [1 :remaining] 99))))
    (when dir
      (let [file (io/file dir "1-allocation.jsonl")]
        (trace/record! file (fn [emit] (doseq [e events] (emit e))))
        (let [saved (trace/read-events file)]
          (is (= (public/replay p events) (public/replay p saved)))
          (site/export! (io/file dir "index.html") [{:name (.getName file) :events saved}]))))))

(deftest controlled-transport
  (let [p @prepared
        pool (isolate/pool 1 8)
        pair (CountDownLatch. 2)
        stopping (CountDownLatch. 1)
        release (CountDownLatch. 1)
        sibling (CountDownLatch. 1)
        exited (promise)
        invoked (atom [])
        transport (fn [{:keys [role request]}]
                    (swap! invoked conj request)
                    (case role
                      "propose" (do (.countDown pair)
                                    (try (.await release)
                                         (catch InterruptedException _
                                           (.countDown stopping)
                                           (.await release)))
                                    (deliver exited true)
                                    "private late reply")
                      "inspect" (do (.countDown pair) (.await sibling) "private proof")
                      "derive" (if (realized? exited) "private alternative" "overlap")))
        journal (trace/journal nil nil)
        rt (runtime/open! p {:capacity 2 :remaining 6 :roles (:roles board)} transport journal)
        author (fn [source facts]
                 (let [input (runtime/sample rt source facts)
                       reply (a/propose! p pool input)]
                   (is (nil? (:error reply)) (str (:error reply)))
                   (runtime/submit! rt input reply)))
        facts {:progress 0 :uncertain 1 :waiting 0 :secret 41}
        fixture #(slurp (io/resource (str "observatory/fixtures/" % ".lain")))]
    (try
      (is (= ["propose" "inspect"] (:start (author (fixture "allocate") facts))))
      (is (await-signal pair))
      (is (= ["derive"] (:waiting (author nil (assoc facts :uncertain 3)))))
      (is (= [:load] (mapv :op (:retained @(:author rt)))))
      (let [older (runtime/sample rt nil facts)
            bad (assoc (offer ["missing"] []) :version (:version older))]
        (is (= "invalid" (:status (runtime/submit! rt older bad))))
        (runtime/observe! rt ["derive"] ["inspect"])
        (is (= "stale" (:status (runtime/submit! rt older
                                   (assoc (offer [] []) :version (:version older) :retained [])))))
        (is (= [:load] (mapv :op (:retained @(:author rt))))))
      (let [revision (author (fixture "reassign") (assoc facts :progress 1))]
        (is (= [[1 "propose"]] (:cancel revision)))
        (is (= [:load :rewrite] (mapv :op (:retained @(:author rt)))))
        (is (= ["derive" "derive"] (get-in revision [:board :offer :credits])))
        (is (await-signal stopping))
        (is (nil? (runtime/receive! rt 0)))
        (is (empty? (:issued (runtime/continue! rt))))
        (is (= 2 (count @invoked)))
        (is (= 4 (:remaining @(:board rt))))
        (.countDown release)
        (let [result (runtime/receive! rt 10000)]
          (is (= "retired" (:status result)))
          (is (not (contains? result :value)))
          (is (= ["derive"] (:start result)))
          (is (= ["inspect" "derive"] (mapv :role (get-in result [:board :busy]))))))
      (is (= "private alternative" (:value (runtime/receive! rt 10000))))
      (is (empty? (:issued (runtime/continue! rt))))
      (runtime/observe! rt ["derive"] ["inspect"])
      (let [hold (author nil (assoc facts :progress 1 :waiting 1))]
        (is (= [1 [] []] ((juxt :idle :start :cancel) hold)))
        (is (= ["derive"] (get-in hold [:board :ready])))
        (is (= 3 (count @invoked))))
      (is (= ["derive"] (:start (author nil (assoc facts :progress 1)))))
      (is (= "private alternative" (:value (runtime/receive! rt 10000))))
      (.countDown sibling)
      (is (= "private proof" (:value (runtime/receive! rt 10000))))
      (is (= 4 (count (distinct @invoked))))
      (is (= 2 (:remaining @(:board rt))))
      (is (empty? @(:threads rt)))
      (check-replay @(:events journal))
      (finally
        (.countDown release)
        (.countDown sibling)
        (runtime/close! rt)
        (isolate/shutdown! pool)))))

(deftest transport-limits
  (doseq [bad [{:capacity 0} {:capacity 129} {:remaining -1} {:roles ["dup" "dup"]}]]
    (is (thrown? Exception (runtime/open! @prepared
                             (merge {:capacity 3 :remaining 1 :roles ["worker"]} bad) identity nil)))))

(deftest supersede-during-drain
  (let [p @prepared
        initial (:board (a/decide p board (offer ["inspect" "derive"] ["derive"])))
        hold (a/decide p initial (assoc (offer ["inspect"] []) :version (:version initial)))
        result ((:arrive p) {:board (:board hold) :request "old"})]
    (is (= [] (:cancel hold)))
    (is (= "retired" (:status result)))
    (is (= [1 []] ((juxt :idle :issued) result)))
    (is (= (:remaining board) (get-in result [:board :remaining])))
    (is (= ["sibling"] (mapv :request (get-in result [:board :busy]))))))

(deftest only-an-eligible-stage-spends-credits
  (let [p @prepared
        folds (atom 0)
        plan (offer ["inspect" "derive"] ["derive" "derive"])
        decide #(a/decide p board %)
        arrive (fn [b token] ((:arrive p) {:board b :request token}))]
    (binding [search/*event* (fn [kind _] (when (= :fold kind) (swap! folds inc)))]
      (is (= {:status "stale"} (decide (assoc plan :version 6))))
      (is (= {:status "invalid"} (decide (assoc-in plan [:plan :coverage] []))))
      (is (= {:status "invalid"} (decide (offer ["derive"] ["inspect"]))))
      (is (zero? @folds))
      (let [draining (:board (decide plan))
            lost (:board ((:lost p) {:board draining :request "old"}))]
        (is (= 2 @folds))
        (is (= ["derive" "derive"] (get-in draining [:offer :credits])))
        (is (= {:status "stale" :board lost} (arrive lost "old")))
        (is (= {:status "stale" :board draining}
               ((:confirm p) {:board draining :request "old"})))
        (is (= "accepted" (:status (arrive draining "sibling"))))
        (let [shared (arrive (assoc draining :shared true) "old")]
          (is (= "retired" (:status shared)))
          (is (nil? (:issued shared)))
          (is (= (:offer draining) (get-in shared [:board :offer]))))
        (is (= 2 @folds))
        (let [released ((:confirm p) {:board lost :request "old"})
              next-board (:board released)]
          (is (= "retired" (:status released)))
          (is (= ["derive"] (mapv :role (:issued released))))
          (is (= ["derive"] (get-in next-board [:offer :credits])))
          (is (= 4 (:remaining next-board)))
          (is (= {:status "stale" :board next-board} (arrive next-board "old")))
          (is (= 4 @folds)))))))

(deftest timer-annotation
  (let [raw {:team ["only"] :credits ["only"] :wake-ms 1500}
        request {:plan (assoc raw :alarm true) :continuation true}
        facts {:timeline [{:source "session" :kind "open" :id 1 :ms 0}]
               :roster {:authors ["only"]}}
        propose (fn [answer observations]
                  (a/proposal! {:author ""} (constantly answer)
                    {:version 2 :source "plan" :observations observations}))]
    (is (= {:version 2 :plan raw :continuation true :alarm true} (propose request facts)))
    (is (= {:version 2 :plan raw :continuation true :alarm true :from-sample true}
           (propose (assoc-in request [:plan :alarm] :sample) facts)))
    (is (= {:version 2 :plan raw :continuation true :alarm true :from-sample true :await-idle true}
           (propose (update request :plan assoc :alarm :sample :await-idle true) facts)))
    (is (:error (propose (assoc request :plan (assoc raw :await-idle true)) facts)))
    (doseq [flag [false nil 1 "true" :sample]]
      (is (:error (propose (assoc-in request [:plan :await-idle] flag) facts))))
    (is (not (a/offer? (:plan request))))
    (is (:error (propose request (dissoc facts :timeline))))
    (is (:error (propose request (dissoc facts :roster))))
    (is (:error (propose (dissoc request :continuation) facts)))
    (doseq [delay [-1 0 0.1 7200001 "50"]]
      (is (:error (propose (assoc-in request [:plan :wake-ms] delay) facts))))
    (doseq [flag [false nil 1 "yes" "sample" :earlier]]
      (is (:error (propose (assoc-in request [:plan :alarm] flag) facts))))
    (is (= raw (:plan (propose {:plan raw} {}))))))

(deftest one-shot-policy-timer
  (let [journal (trace/journal nil nil)
        gate (CountDownLatch. 1)
        rt (runtime/open! @prepared {:roles ["only"] :remaining 3 :capacity 1}
             (fn [_] (.await gate) "done") journal)
        offer {:team ["only"] :credits [] :wake-ms 60000}
        submit (fn [plan arm?]
                 (let [s (runtime/sample rt "author" {})]
                   (runtime/submit! rt s (cond-> {:plan plan :version (:version s)}
                                           arm? (assoc :alarm true)))))
        expire #(reset! (:wake-at rt) (dec (System/nanoTime)))]
    (try
      (is (= "scheduled" (:status (submit (assoc offer :credits ["only"]) true))))
      (is (nil? (runtime/take-timer! rt)))
      (expire)
      (is (= "invalid" (:status (submit (assoc offer :team ["unknown"]) false))))
      (let [before @(:board rt)]
        (is (= {:turn 1 :delay 60000} (runtime/take-timer! rt)))
        (is (nil? (runtime/take-timer! rt)))
        (is (= before @(:board rt))))
      (is (= "scheduled" (:status (submit offer true))))
      (expire)
      (is (= "scheduled" (:status (submit offer false))))
      (expire)
      (is (nil? (runtime/take-timer! rt)))
      (is (= "scheduled" (:status (submit offer true))))
      (expire)
      (.countDown gate)
      (.join ^Thread (first (vals @(:threads rt))) 5000)
      (is (nil? (runtime/take-timer! rt)))
      (is (= "done" (:value (runtime/receive! rt 1000))))
      (is (= 1 (count (filter #(= "wake" (:action %)) @(:events journal)))))
      (is (= 2 (:remaining (public/replay @prepared @(:events journal)))))
      (finally (.countDown gate) (runtime/close! rt)))))

(deftest sampled-delay-includes-the-decision
  (let [journal (trace/journal nil nil)
        rt (runtime/open! @prepared {:roles ["only"] :remaining 2 :capacity 1}
                          (constantly "done") journal)
        ask #(update (runtime/sample rt "author" {}) :sampled-at-ns - 120000000000)
        submit (fn [s sampled?]
                 (runtime/submit! rt s (cond-> {:plan {:team ["only"] :credits [] :wake-ms 60000}
                                                :version (:version s) :alarm true :continuation true}
                                         sampled? (assoc :from-sample true))))]
    (try
      (let [s (ask)]
        (is (= "scheduled" (:status (submit s true))))
        (is (= (+ (:sampled-at-ns s) 60000000000) @(:wake-at rt)))
        (is (not (contains? (:callback @(:author rt)) :sampled-at-ns)))
        (is (= {:turn 1 :delay 60000} (runtime/take-timer! rt)))
        (is (nil? (runtime/take-timer! rt))))
      (let [s (ask)]
        (is (= "invalid" (:status (submit (dissoc s :sampled-at-ns) true))))
        (is (= "scheduled" (:status (submit s false))))
        (is (nil? (runtime/take-timer! rt))))
      (finally (runtime/close! rt)))))

(deftest wake-does-not-release-a-worker
  (let [journal (trace/journal nil nil)
        gate (CountDownLatch. 1)
        rt (runtime/open! @prepared {:roles ["only"] :remaining 2 :capacity 1}
                          (fn [_] (.await gate) "done") journal)
        plan {:version 0 :plan {:team ["only"] :credits ["only"] :wake-ms 0}}]
    (try
      (runtime/submit! rt (runtime/sample rt nil {}) plan)
      (let [before @(:board rt)]
        (is (= {:status "wake" :board before} (runtime/receive! rt)))
        (is (= 1 (count @(:threads rt))))
        (is (= 1 (:remaining @(:board rt))))
        (is (= 1 (count (:busy (public/replay @prepared @(:events journal)))))))
      (.countDown gate)
      (is (= "done" (:value (runtime/receive! rt 10000))))
      (finally (.countDown gate) (runtime/close! rt)))))

(deftest goal-evidence-stops-speculation
  (let [p @prepared
        run 'swe:active
        owner (live/open! (world/source (live/install (controller/compiler))
                                        "seek.lain" (programs/composed "seek")))
        state #(live/state owner run)
        requests #(search/requests (state))
        submit #(live/submit! owner run (assoc %1 :value %2))
        roles ["speculate" "another"]
        journal (trace/journal nil nil)
        latch (CountDownLatch. 1)
        stop (CountDownLatch. 1)
        calls (atom [])
        rt (runtime/open! p {:capacity 1 :remaining 3 :roles roles
                             :objective {:owner owner :run run :target "integrated"}}
                          (fn [issue] (swap! calls conj issue) (.countDown latch) (.await stop)) journal)
        issue! (fn [sample]
                 (runtime/submit! rt sample
                   (assoc (offer roles roles) :version (:version sample))))]
    (try
      (is (= ["speculate"] (:start (issue! (runtime/sample rt nil {})))))
      (is (await-signal latch))
      (let [[first-job peer] (requests)
            previous (runtime/sample rt nil {})
            pending (runtime/receive! rt 0)]
        (is (nil? pending))
        (is (= "pending" (:status (runtime/check-goal! rt))))
        (submit first-job "refuted")
        (let [[kept repair] (requests)]
          (is (= peer kept))
          (is (seq (get-in (state) [:machine :waiting (:ticket repair) :state :knowledge :entries])))
          (is (thrown? Exception (submit first-job true)))
          (submit kept true)
          (is (= "pending" (:status (runtime/check-goal! rt))))
          (is (= 1 (count @(:threads rt))))
          (submit repair true))
        (let [completed (:machine (state))
              lost-support (update-in completed [:answers 0 :observations]
                                      #(mapv (fn [o] (assoc o :evidence #{})) %))
              decision ((:objective p) {:board @(:board rt) :machine lost-support :target "integrated"})]
          (is (= :completed (:status completed)))
          (is (= "pending" (:status decision)))
          ;; A remote cancellation may still be awaiting server confirmation
          ;; when the DDB goal finishes. No deferred grant may revive it.
          (let [token [1 "speculate"]
                lost ((:lost p) {:board @(:board rt) :request token})
                won ((:objective p) {:board (:board lost) :machine completed :target "integrated"})
                late ((:confirm p) {:board (:board won) :request token})]
            (is (= "verified" (:status won)))
            (is (= [token] (get-in won [:board :unconfirmed])))
            (is (empty? (:cancel won)))
            (is (= "retired" (:status late)))
            (is (empty? (:issued late)))
            (is (empty? (get-in late [:board :busy])))))
        (let [verified (runtime/check-goal! rt)]
          (is (= "verified" (:status verified)))
          (is (= 2 (:premise-count verified)))
          (is (= [[1 "speculate"]] (:cancel verified)))
          (is (empty? (get-in verified [:board :offer :credits]))))
        (is (= "stale" (:status (issue! previous))))
        (is (= "stale" (:status (issue! (runtime/sample rt nil {})))))
        (is (= "stale" (:status (runtime/check-goal! rt))))
        (is (= "retired" (:status (runtime/receive! rt 10000))))
        (is (nil? (runtime/receive! rt)))
        (is (empty? (:issued (runtime/continue! rt))))
        (is (= 1 (count @calls)))
        (is (= 2 (:remaining @(:board rt))))
        (let [events @(:events journal)
              final (public/replay p events)]
          (is (:sealed final))
          (is (empty? (:busy final)))
          (is (= 3 (:proof-version (first (filter #(= "verified" (:action %)) events)))))
          (is (not (re-find #"speculate|refuted|integrated|another" (trace/encode events))))
          (when-let [dir (System/getenv "OBS_ALLOCATION_DIR")]
            (let [file (io/file dir "3-objective.jsonl")]
              (trace/record! file (fn [emit] (doseq [e events] (emit e))))
              (site/export! (io/file dir "objective.html")
                            [{:name (.getName file) :events (trace/read-events file)}])))))
      (finally
        (.countDown stop)
        (runtime/close! rt)
        (host/close! owner)))))

(deftest feedback-before-new-grants
  (let [p @prepared
        decision (fn [value] (a/decide p board (assoc-in (offer ["propose" "inspect"] [])
                                                        [:plan :feedback-first] value)))
        active (:board (decision true))
        observe (fn [b n withdrawn]
                  ((:observe p) {:board b :ready ["derive"] :protected []
                                 :withdrawn withdrawn :queued-count n}))]
    (is (= "invalid" (:status (decision 1))))
    (is (true? (:consume (observe active 1 []))))
    (is (false? (:consume (observe active 0 []))))
    (is (false? (:consume (observe (:board (decision false)) 1 []))))
    (is (false? (:consume (observe active 1 ["inspect"]))))
    (is (false? (:consume (observe (assoc active :draining ["old"]) 1 []))))))

(deftest covered-readiness-after-an-arrival
  (let [p @prepared
        decision (fn [value] (a/decide p board (assoc-in (offer ["propose" "inspect"] [])
                                                         [:plan :coverage] value)))
        active (:board (decision ["propose" "inspect" "inspect"]))
        arrive (fn [b req] (:board ((:arrive p) {:board b :request req})))
        returned (arrive active "old")
        observe (fn [b ready withdrawn]
                  ((:observe p) {:board b :ready ready :protected []
                                 :withdrawn withdrawn :queued-count 0}))
        wait (observe returned ["derive"] [])]
    (doseq [bad [nil 1 false [] ["propose"] ["propose" "inspect" "unknown"] ["inspect" 9 "inspect"]]]
      (is (= {:status "invalid"} (decision bad)) (pr-str bad)))
    (is (false? (:consume (observe active [] []))))
    (is (true? (:covered wait)))
    (is (true? (:consume wait)))
    (is (= ["derive"] (:ready wait)))
    (is (= (:busy returned) (:busy wait)))
    (is (= (:remaining returned) (:remaining wait)))
    (is (false? (:consume (observe wait ["derive"] []))) "timer wake forces reconsideration")
    (is (false? (:consume (observe returned ["propose" "derive"] []))) "new group")
    (is (false? (:consume (observe returned ["derive"] ["inspect"]))))
    (is (false? (:consume (observe (assoc returned :draining ["sibling"]) ["derive"] []))))
    (is (false? (:consume (observe (arrive wait "sibling") [] []))) "nothing running")
    (is (false? (:consume (observe (:board ((:lost p) {:board active :request "old"}))
                                  ["derive"] []))))
    (let [changed (a/decide p wait {:version (:version wait)
                                    :plan {:team ["inspect" "derive"] :credits ["derive"]
                                           :coverage (:roles board) :wake-ms 100}})]
      (is (= ["derive"] (:start changed)))
      (is (false? (:consume (observe (arrive (:board changed) "sibling") ["inspect"] [])))
          "the latest offer can split the original group"))))

(deftest resampling-preserves-lexical-context
  (let [worker (isolate/open!)
        query #(isolate/query! worker %)
        offer-source "(define empty (allocation:offer (data:vector) (data:vector) 400))
                      (define accepted empty)
                      (define wake-on (data:vector))
                      (define on-wake
                        (network [events b]
                          (let-cell [bound resume]
                            (define bound (data:get b :progress))
                            (define resume
                              (network [events latest]
                                (allocation:resample
                                  (data:put empty :wake-ms (+ bound (data:get latest :progress))))))
                            (data:record :plan empty :wake wake-on :then resume))))"
        rt (runtime/open! @prepared {:roles ["one"] :capacity 1 :remaining 3}
                          (fn [_] (throw (ex-info "Unexpected worker" {}))) nil)
        ask (fn [source n]
              (let [s (runtime/sample rt source {:progress n})
                    answer (a/proposal! @prepared query s)]
                (is (= "scheduled" (:status (runtime/submit! rt s answer))) (:error answer))
                answer))]
    (try
      (ask offer-source 2)
      (is (not (:resample (ask nil 10))))
      (let [checkpoint (:callback @(:author rt))
            first-sample (ask nil 3)
            second-sample (ask nil 4)]
        (is (every? :resample [first-sample second-sample]))
        (is (every? :reused [first-sample second-sample]))
        ;; A warm evaluator can still need a new application when the
        ;; previous decision transferred control to this closure.
        (is (pos? (get-in first-sample [:phases-ns :connect])))
        (is (zero? (get-in second-sample [:phases-ns :connect])))
        (is (= [13 14] (mapv #(get-in % [:plan :wake-ms]) [first-sample second-sample])))
        (is (= 2 (count (:origin checkpoint))))
        (is (= checkpoint (:callback @(:author rt))))
        ;; Displace the worker's cache, then reconstruct the same closure.
        (is (= 7 (:plan (query {:plan "(define accepted 7)"}))))
        (let [rebuilt (ask nil 6)]
          (is (false? (:reused rebuilt)))
          (is (pos? (get-in rebuilt [:phases-ns :connect])))
          (is (= 16 (get-in rebuilt [:plan :wake-ms])))
          (is (= checkpoint (:callback @(:author rt)))))
        (is (= 3 (:remaining @(:board rt))))
        ;; Other caller protocols still require a network continuation.
        (is (string? (:error (query {:plan (str (:author @prepared) "\n" offer-source)
                                    :origin (:origin checkpoint) :observations {:progress 5}})))))
      (finally (runtime/close! rt) (isolate/close! worker)))))

(deftest resampling-delivers-fresh-rows-and-boards
  (let [worker (isolate/open!)
        plan "(define accepted 0)
              (define wake-on (data:vector))
              (define on-wake
                (network [rows b]
                  (data:record :plan (data:vector (data:get b :n) (data:count rows)
                                                    (data:get (data:first rows) :source))
                               :wake wake-on :then :resample)))"
        row {:id 1 :ms 0 :kind "trial" :source "north"}
        sample {:plan plan :origin [{}] :timed? true :allow-resample true}
        ask (fn [n rows]
              (isolate/query! worker (assoc sample :observations {:n n :timeline rows})))]
    (try
      (is (:continuation (isolate/query! worker {:plan plan})))
      (let [a (ask 1 [row])
            b (ask 2 [(assoc row :source "west") (assoc row :id 2)])
            c (ask 1 [row])]
        (is (every? :resample [a b c]))
        (is (= [[1 1 "north"] [2 2 "west"] [1 1 "north"]] (mapv :plan [a b c])))
        (is (= [false true true] (mapv #(zero? (get-in % [:phases-ns :connect])) [a b c]))))
      ;; A rejected input cannot poison the unfilled checkpoint or skip
      ;; validation. The next valid sample rebuilds from the original history.
      (is (string? (:error (ask 8 [(assoc row :exit 256)]))))
      (let [fresh (ask 3 [(assoc row :source "east")])]
        (is (false? (:reused fresh)))
        (is (= [3 1 "east"] (:plan fresh))))
      (finally (isolate/close! worker)))))

(deftest ordered-selectors-compose-in-the-isolated-world
  (let [worker (isolate/open!)
        query #(isolate/query! worker %)
        program "(define offer (network [label]
                   (network [s b] (data:record :order (data:vector label)
                                     :trials (data:vector (data:vector label))))))
                 (define nobody (network [s b] :none))
                 (define prefer (network [b a] (< (data:first b) (data:first a))))
                 (define a (offer 2))
                 (define b (offer 1))
                 (define c (offer 3))
                 (define pick (network [left right] (allocation:prefer prefer left right)))
                 (define run (network [selector] (selector 0 (data:record))))
                 (define accepted (data:vector
                   (run (pick (pick a b) c)) (run (pick a (pick b c)))
                   (run (pick nobody a)) (run (pick a nobody))
                   (run (pick nobody nobody))))"]
    (try
      (let [result (query {:plan (str (:author @prepared) "\n" program)})
            [left right left-id right-id none] (:plan result)]
        (is (nil? (:error result)) (:error result))
        (is (= [1] (:order left) (:order right)))
        (is (= [[1] [2] [3]] (:trials left)))
        (is (= [[1] [3] [2]] (:trials right)))
        (is (= {:order [2] :trials [[2]]} left-id right-id))
        (is (= :none none)))
      (finally (isolate/close! worker)))))
