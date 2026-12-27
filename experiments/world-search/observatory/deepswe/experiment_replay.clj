;; Private offline export only. Recheck the public ledger first. Show
;; only the installed demonstration programs and their two known routes.
(require '[clojure.java.io :as io] '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.trace :as t] '[observatory.allocation :as a]
         '[observatory.allocation-trace :as trace] '[observatory.site :as site]
         '[search.adapter :as s])

(defn script [name]
  (slurp (io/resource (str "observatory/deepswe/" name ".lain"))))

(defn annotations [events]
  (let [programs (mapv script ["dialogue_initial" "experiment_open" "experiment_repair" "experiment_reuse"])
        orders (filterv #(= "order" (:kind %)) events)]
    (assert (= programs (vec (keep :source orders))))
    (:annotations
      (reduce
        (fn [{:keys [prior active annotations]} {:keys [source decision elapsed]}]
          (let [{:keys [trials retained observations]} decision
                {:keys [timeline turn]} observations
                code (or source active)
                info (cond-> {:source code :duration (Math/round (* 1000.0 (double elapsed)))
                              :events (mapv #(select-keys % [:source :ms :kind :exit]) timeline)}
                       (and prior source) (assoc :prior prior))
                fields (cond-> {:experiment info}
                         trials (assoc :trials trials :strategy retained))]
            (assert (= "scheduled" (:status decision)))
            (assert (every? #(contains? #{"session" "left" "right" "tool" "late"} (:source %)) timeline))
            (when trials
              (assert (and (= 2 (count trials)) (= (first trials) (mapv :role (:issued decision)))
                           (every? #{"left" "right" "tool"} (mapcat identity trials))
                           (seq retained)))
              (doseq [{:keys [op source name]} retained]
                (case op
                  "load" (assert (some #(= source (str "(define route (strategy:instrument (network [n] (data:vector \"" % "\"))))"))
                                       ["left" "right"]))
                  "rewrite" (assert (and (= "route" name)
                                         (= source "(define route (strategy:instrument (network [n] (data:vector \"tool\")))\n)"))))))
            {:prior (if trials turn prior) :active code :annotations (assoc annotations turn fields)}))
        {} orders))))

(defn view [prepared root id]
  (let [path (io/file root id)
        ledger (t/read-events (io/file path "leases.jsonl"))
        board (trace/replay prepared ledger)
        [context & more] (filter #(str/ends-with? (.getName %) "-context.jsonl")
                                 (file-seq (io/file path "replay")))
        contexts (t/read-events context)
        rows (mapv #(json/read-str % :key-fn keyword)
                   (str/split-lines (slurp (io/file path "events.jsonl"))))
        details (annotations rows)
        actors ["architect" "left" "right" "tool" "late"]
        label (zipmap actors (:roles (first ledger)))
        attach (fn [{:keys [action version seq issued] :as event}]
                 (if (= "scheduled" action)
                   (let [data (get details version)
                         previous (get-in data [:experiment :prior])]
                     (assert (and data (= version seq) (or (not previous) (:trials (get details previous)))))
                     (when (:trials data)
                       (assert (= (mapv label (first (:trials data))) (mapv second issued))))
                     (merge event data))
                   event))
        title (str (str/capitalize id) " input")
        events (update (mapv attach ledger) 0 assoc :title title
                       :scripted (zipmap (:roles (first ledger)) actors))]
    (assert (and (:sealed board) (empty? (:busy board)) (empty? more)
                 (= 12 (count (filter :packet contexts)))
                 (= 11 (count details) (count (filter :experiment events)))
                 (= 2 (count (filter :trials events)))))
    (println id (count ledger) "events, choices at" (mapv :seq (filter :trials events)))
    [{:name (str id " input · policies") :events events}
     {:name (str id " input · evidence") :events (assoc-in contexts [0 :title] title)}]))

(defn phases [root]
  (let [report (json/read-str (slurp (io/file root "audit.json")) :key-fn keyword)
        ms (fn [id i] (if (neg? i) 0 (Math/round (* 1000.0 (double (get-in report [id :times i]))))))]
    {:name "clock" :events
     (mapv
       (fn [i [label detail]]
         (let [delta (fn [arm] (- (ms arm i) (ms arm (dec i))))]
           (cond-> {:type "phase" :seq i :label label :detail detail
                    :baseline (ms :left i) :ms (ms :right i)
                    :prior (delta :left) :duration (delta :right)}
             (zero? i)
             (assoc :title "Time to proof" :mode "Offline"
                    :series ["Left input" "Right input"]
                    :note "Scripted turns and local Git. Both use the same programs. Only the probe file location differs. This clock includes interpreter startup."))))
       (range)
       [["Planner" "Only the planner receives the first grant."]
        ["Four workers" "Two workers probe, one finds the scale and one attempts an independent solution."]
        ["Choose a route" "The agent program compares the shared exit codes and retains the successful route."]
        ["Use the winner" "The next revision reads the retained Situation and assigns the same worker."]
        ["Backjump" "A public check rejects 41. The independent request stays active."]
        ["Prune" "DDB recognizes the same patch and skips a second check."]
        ["Select reviewer" "A new isolated evaluator restores the original route. The callback compares it with a revision."]
        ["Use revised rule" "The next agent program recovers the reviewer from the retained rewrite."]
        ["Proof" "The new candidate passes the check. Three premises justify handoff."]
        ["Retire" "The pending reply is discarded. All four slots are idle."]
        ["Fresh check" "The patch produced 42 in a clean repository."]])}))

(let [[root] *command-line-args*
      prepared (a/prepare (s/prepare))]
  (site/export! (io/file root "replay.html")
                (conj (vec (mapcat #(view prepared root %) ["left" "right"])) (phases root))))
(shutdown-agents)
