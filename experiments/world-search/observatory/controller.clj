(ns observatory.controller
  "Build a trusted flow from validated identifiers. Generated Lain never runs here."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [observatory.library :as library]
            [observatory.tasks :as tasks]
            [observatory.trace :as trace]
            [propagators.ids :as ids]
            [search.adapter :as search]
            [search.flow :as flow]
            [world.primitives :as w]))

(defn compiler []
  (library/prepare (into {} (for [i (range 12)] [(symbol (str "receipt" i)) (ids/new-node-id)]))))

(defn with-scheduling [lib]
  (-> lib (w/library "observatory/notice.lain")
          (w/library "observatory/scheduling.lain")
          (w/library "observatory/teams.lain")))

(defn- team [lib & programs]
  (let [source (str/join "\n" (map #(slurp (io/resource (str "observatory/" % ".lain"))) programs))
        base (with-scheduling (w/library lib "observatory/exploration.lain"))]
    {:source source :select (search/prepare-query (search/open-flow base source) :next)}))

(defn prepare []
  (let [lib (compiler)]
    {:library lib :team (delay (team lib "team"))
     :dispatch (delay (team lib "team" "admission"))
     :layout (w/base (w/result (w/source lib "layout" (tasks/resource "layout")) "layout"))}))

(defn- declarations [op i {:keys [id]}]
  (str "(define valid" i " (= receipt" i " true))\n"
       "(define worker" i " (agent :flash " (pr-str id) " (data:vector :" op " :repair)))\n"
       "(define work" i "\n  (recover (" op " worker" i " (data:record :id " (pr-str id)
       "\n              :port (cell:reference receipt" i ") :cell (cell:reference valid" i ")))\n"
       "           agent:retry))\n"))

;; Schema 1 replay and the older SWE protocol used explicit stage barriers.
(defn source
  ([waves] (source waves {}))
  ([waves {:keys [operation external-deadlines?] :or {operation :implement}}]
  (when-not (#{:delegate :implement} operation)
    (throw (ex-info "Unsupported assignment operation" {})))
  (let [jobs (vec (mapcat identity waves))
        index (zipmap jobs (range))
        wave (fn [jobs]
               (str "(all (data:vector "
                    (str/join " " (map #(str "work" (index %)) jobs)) "))"))
        goal (reduce #(str "(and " %1 " " %2 ")") (map #(str "valid" %) (range (count jobs))))
        body (reduce #(str "(then " (wave %2) "\n      " %1 ")")
                     "(verify (cell:reference accepted))" (reverse waves))]
    (str (apply str (map-indexed (partial declarations (name operation)) jobs))
         "(define accepted " goal ")\n"
         "(flow:begin (initial-situation (world:current))\n"
         "  (with-tracer (trace:continuations \"run\")\n"
         (if external-deadlines?
           (str "    " body "))")
           (str "    (with-budget (data:record :steps 200 :calls 24 :tokens 160000 :ms 600000)\n"
                "      " body ")))"))))))

(defn open-source [waves]
  ;; Supply the validated role names and input wires. Composition, retry,
  ;; scope and the postcondition are part of the trusted Lain program.
  (str (slurp (io/resource "observatory/team-goal.lain"))
       (when (some :alternatives (mapcat identity waves))
         (slurp (io/resource "observatory/competition.lain")))
       "\n(define team:root\n  (team:group"
       (apply str (map-indexed
                   (fn [i {:keys [id alternatives]}]
                     (let [job (str "(team:job " (pr-str id) " receipt" i ")")]
                       (str "\n    " (if alternatives
                                      (str "(team:contest " job " (data:vector "
                                           (str/join " " (map (comp pr-str :id) alternatives)) "))")
                                      job))))
                   (mapcat identity waves)))
       "))\n(define accepted (team:valid team:root))\n"
       "(define team:search (team:solve (cell:reference accepted) (team:work team:root)))\n"
       "(search:observe \"team\" team:search)"))

(defn- certification-source [schema]
  (let [source (slurp (io/resource "search/certify.lain"))]
    (if (= schema 3)
      ;; Reconstruct the original declaration from trusted source. Never
      ;; compile the controller text supplied by a journal.
      (-> source
          (str/replace #"(?m)^    \(define resume-(work|at) .*\n" "")
          (str/replace "resume-at certify:row" "certify:resume certify:row"))
      source)))

(defn- build-contract [waves contracts schema]
  (let [jobs (vec (mapcat identity waves))
        wires (zipmap (map :id jobs) (map #(str "job" %) (range)))
        names (fn [xs] (str "(data:vector " (str/join " " (map pr-str xs)) ")"))
        group (fn [ids] (str "(team:group " (str/join " " (map wires ids)) ")"))]
    (str (slurp (io/resource "observatory/team-goal.lain"))
         (slurp (io/resource "observatory/competition.lain"))
         (certification-source schema)
         (slurp (io/resource "observatory/contract.lain"))
         (when (= schema 4)
           (str (slurp (io/resource "search/receive.lain"))
                (slurp (io/resource "search/incremental.lain"))
                (slurp (io/resource "observatory/arrival.lain"))))
         (apply str (map-indexed
                     (fn [i {:keys [id needs alternatives]}]
                       (let [job (str "(joint:job " (pr-str id) " " (names needs) " receipt" i ")")]
                         (let [work (if alternatives
                                      (str "(joint:contest " job " " (names (map :id alternatives)) ")")
                                      job)]
                           (str "\n(define " (wires id) " "
                                (if (= schema 4) (str "(joint:offer " work ")") work) ")")))) jobs))
         "\n(define team:root " (group (map :id jobs)) ")\n"
         "(define team:checks (team:group"
         (apply str (for [{:keys [id needs]} contracts]
                      (str "\n  (joint:check " (pr-str id) " " (group needs) ")")))
         "))\n(define accepted (and (team:valid team:root) (team:valid team:checks)))\n"
         "(define team:search (" (if (= schema 4) "joint:follow" "joint:solve")
         " team:root team:checks (cell:reference accepted)))\n"
         "(search:observe \"team\" team:search)")))

(defn contract-source
  "Generate the current team program, or reproduce a supported journal version."
  ([waves contracts] (contract-source waves contracts 4))
  ([waves contracts schema]
   (when-not (#{3 4} schema)
     (throw (ex-info "Unsupported public interaction schema" {:schema schema})))
   (build-contract waves contracts schema)))

(defn emit-step! [emit {:keys [ready waiting joins steps inboxes]}]
  (let [state (:state (first ready))
        parked (count (filter :request (mapcat identity (vals inboxes))))
        event (cond-> {:type :step :step steps :op (or (get-in state [:next :op]) :apply)
                       :ready (count ready) :waiting (count waiting) :joins (count joins)}
                (pos? parked) (assoc :parked parked))]
    (when-let [fields (trace/project (:tracer state) event)]
      (emit :step (dissoc fields :type)))))

(defn measure! [metrics {:keys [joins] :as machine}]
  (let [tasks (flow/tasks machine)
        worlds (concat (map #(get-in % [:state :situation]) tasks)
                       (keep #(get-in % [:parent :situation]) (mapcat :frames tasks))
                       (for [join (vals joins) s (concat (:left join) (:right join))] (:situation s)))]
    (vswap! metrics update :peak-checkpoints max
            (count (set (mapcat #(map (comp :id w/lineage :world)
                                       (take-while map? (iterate :parent %))) worlds))))
    (vswap! metrics update :peak-futures max (count tasks))))

(defn drain [cursor emit metrics]
  (loop [{:keys [machine] :as cursor} cursor]
    (measure! metrics machine)
    (if (= :running (:status machine))
      (do (emit-step! emit machine) (recur (search/step cursor)))
      cursor)))
