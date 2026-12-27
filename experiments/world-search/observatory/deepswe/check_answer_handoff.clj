;; Replay the order that first admitted the guided worker. The alternatives
;; change only the planner's last public event at that same decision.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))

(defn advance [library author {:keys [source decision] :as event}]
  (let [declaration (if source
                      {:source (a/recorded-source library event) :prior (:retained author)}
                      (:callback author))]
    (assert (and (:source declaration) (= "scheduled" (:status decision))
                 (nil? (:reentry decision))))
    (rt/next-author author (assoc declaration :observations (:observations decision))
                    (assoc decision :continuation true))))

(let [[package events output] *command-line-args*
      {:keys [library]} (decode (slurp package))
      orders (with-open [r (clojure.java.io/reader events)]
               (into [] (comp (map decode) (filter #(= "order" (:kind %)))) (line-seq r)))
      [first-worker & others] (filter #(some (fn [item] (= "late" (:role item)))
                                             (get-in % [:decision :issued])) orders)
      prefix (take-while #(not= % first-worker) orders)
      author (reduce (partial advance library) {} prefix)
      {:keys [observations offer brief]} (:decision first-worker)
      last-event (peek (:timeline observations))
      alter-last (fn [k v] (assoc-in observations [:timeline (dec (count (:timeline observations))) k] v))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      evaluate (fn [board]
                 (let [sample (assoc (:callback author) :observations board
                                     :allow-restart true :version (:turn board))
                       reply (a/propose! prepared pool sample)]
                   (assert (and (:continuation reply) (:plan reply)) (select-keys reply [:error]))
                   (decode (json/write-str (select-keys reply [:plan :brief])))))]
  (try
    (assert (and (nil? (:source first-worker)) (:callback author)
                 (= ["tool"] (get-in observations [:roster :running]))
                 (= ["architect" "signal-late"] ((juxt :source :kind) last-event))))
    (let [actual (evaluate observations)
          silent (evaluate (update observations :timeline pop))
          keep-order (evaluate (alter-last :kind "signal-tool"))
          other-role (evaluate (alter-last :source "tool"))
          result {:turn (:turn observations) :actual actual :silent silent
                  :keep-order keep-order :other-role other-role}]
      (spit output (json/write-str result))
      (assert (and (= actual {:plan offer :brief brief}) (:next brief)
                   (= ["late"] (:credits offer)) (= ["tool" "late"] (:team offer))
                   (= silent keep-order other-role)
                   (= ["tool"] (get-in silent [:plan :team]))
                   (empty? (get-in silent [:plan :credits])) (nil? (:brief silent))))
      (println "Verified planner signal on logged observation" (:turn observations)
               "and identical next offers on three controls"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
