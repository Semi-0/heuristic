(ns guided.guide
  "Host boundary for bounded model choices. Only Lain checks the candidate."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [lain-harness.completion :as completion]
            [search.adapter :as search]
            [world.primitives :as world]))

(defn prepare []
  (world/library (search/prepare) "guided/choices.lain"))

(defn- pending-choice [cursor {:keys [ticket cell]}]
  ;; The wait record remains private. Project just the prompt and menu.
  (let [{:keys [port question choices rejected]}
        (get-in cursor [:machine :waiting ticket :state :guide])]
    (when (= port cell)
      (when-not (and (vector? question) (seq question) (every? string? question)
                     (vector? choices) (every? world/scalar? choices)
                     (= (count choices) (count (set choices))))
        (throw (ex-info "Expected prompt lines and distinct scalar choices" {})))
      (let [excluded (set rejected)
            menu (into (sorted-map)
                       (remove (fn [[_ v]] (contains? excluded v)))
                       (map-indexed vector choices))]
        {:menu menu
         :messages [{:role "system" :content "Solve the problem. Return only the decimal ID of one available choice, with no other text."}
                    {:role "user" :content (str (str/join "\n" question)
                                                "\nPreviously rejected values: " (pr-str rejected)
                                                "\nAvailable choices (ID to value): " (pr-str menu))}]}))))

(defn- propose [transport {:keys [menu messages]}]
  (try
    (let [{:keys [kind text truncated? finish-reason tool-calls]}
          (transport {:id (str (random-uuid)) :messages messages
                      :cancelled? #(.isInterrupted (Thread/currentThread))})
          id (when (and (string? text) (re-matches #"(0|[1-9][0-9]*)" (str/trim text)))
               (parse-long (str/trim text)))]
      (cond
        (= :error kind) {:stop :transport-error}
        (and (= :reply kind) (= "stop" finish-reason) (not truncated?)
             (empty? tool-calls) id (contains? menu id))
        {:value (get menu id)}
        :else {:stop :invalid-reply}))
    (catch InterruptedException e (throw e))
    (catch Exception _ {:stop :transport-error})))

(defn run
  "Drive a cursor to completion, an ordinary external wait or a bounded stop.
   Each budget applies to this invocation. The returned cursor can be resumed."
  [initial transport {:keys [max-calls max-steps] :or {max-calls 8 max-steps 200}}]
  (when-not (and (nat-int? max-calls) (nat-int? max-steps))
    (throw (ex-info "Expected nonnegative call and transition budgets" {})))
  (loop [cursor initial steps 0 calls 0 proposals []]
    (let [status (get-in cursor [:machine :status])
          result {:cursor cursor :status status :steps steps :calls calls :proposals proposals}]
      (cond
        (= status :running)
        (if (< steps max-steps)
          (recur (search/step cursor) (inc steps) calls proposals)
          (assoc result :status :step-limit))

        (= status :suspended)
        (let [request (first (search/requests cursor))
              choice (pending-choice cursor request)]
          (cond
            (nil? choice) result
            (empty? (:menu choice)) (assoc result :status :no-candidates)
            (>= steps max-steps) (assoc result :status :step-limit)
            (>= calls max-calls) (assoc result :status :call-limit)
            :else
            (let [{:keys [stop value]} (propose transport choice)]
              (if stop
                (assoc result :calls (inc calls) :status stop)
                (recur (search/resume cursor (assoc request :value value))
                       steps (inc calls) (conj proposals value))))))

        :else result))))

(defn example [library]
  (search/open-flow library (slurp (io/resource "guided/cycles.lain"))))

(defn scripted [texts]
  (let [remaining (atom (seq texts))]
    (fn [_]
      (let [[prior _] (swap-vals! remaining next)]
        {:kind :reply :text (first prior) :finish-reason "stop"}))))

(defn -main [& [mode]]
  (let [live? (= "live" mode)
        transport (if live?
                    (completion/completion-transport
                     (cond-> {:timeout-ms 120000}
                       (System/getenv "GUIDE_ENDPOINT") (assoc :endpoint (System/getenv "GUIDE_ENDPOINT"))
                       (System/getenv "GUIDE_MODEL") (assoc :model (System/getenv "GUIDE_MODEL"))
                       (System/getenv "GUIDE_API_KEY") (assoc :api-key (System/getenv "GUIDE_API_KEY"))))
                    (scripted ["4" "2" "3"]))
        result (run (example (prepare)) transport {})]
    (prn (assoc (dissoc result :cursor)
                :mode (if live? :live :scripted)
                :answers (mapv :value (get-in result [:cursor :machine :answers]))))
    (shutdown-agents)
    (when-not (= :completed (:status result)) (System/exit 1))))
