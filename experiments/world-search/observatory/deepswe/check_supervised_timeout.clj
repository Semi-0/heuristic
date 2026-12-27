;; Re-evaluate the exact rejection and deadline from the private journal.
;; The standby policy reads neither the late reply nor a later board.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))
(let [[saved current events output] *command-line-args*
      orders (with-open [r (io/reader events)]
               (into [] (comp (map decode) (filter #(= "order" (:kind %)))
                              (map :decision) (filter #(= "scheduled" (:status %)))) (line-seq r)))
      [_ entry _ failure timeout] orders
      role (first (:cancel timeout))
      sample (:observations timeout)
      clock (get-in sample [:clock :elapsed-ms])
      cut (get-in failure [:brief :planner-until-ms])
      _ (assert (and (= "architect" (second role)) (<= cut clock)
                     (= ["architect" "tool"] (mapv :role (:issued failure)))
                     (= ["stopped" "active" "idle"] (get-in timeout [:brief :states]))
                     (= "timer" (:kind (peek (:timeline sample))))))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      evaluate (fn [config b]
                 (let [{:keys [library program]} config
                       reply (a/propose! prepared pool
                               {:source [library program] :origin [(:observations entry)]
                                :allow-restart true :observations b :version (:turn b)})]
                   (assert (and (:resample reply) (:plan reply)) (select-keys reply [:error]))
                   (decode (json/write-str (select-keys reply [:plan :brief])))))
      snapshot (fn [d] {:plan (:offer d) :brief (:brief d)})
      old (decode (slurp saved))
      new (decode (slurp current))]
  (try
    (let [recorded (evaluate old sample)
          rejection (evaluate new (:observations failure))
          changed (evaluate new sample)
          occupied (evaluate new (assoc sample :busy (:capacity sample)))
          result {:observed-ms clock :cutoff-ms cut :baseline recorded :rejection rejection
                  :timeout changed :occupied occupied}]
      (spit output (json/write-str result))
      (assert (= recorded (snapshot timeout)))
      (assert (= (:plan rejection) (:offer failure)))
      ;; register_channel aligns all numeric columns to the widest one.
      (let [columns (select-keys (:brief rejection) [:save-state :save-clock :save-due-ms :save-task :save-note])
            width (apply max (map count (vals columns)))]
        (assert (= (update-vals columns #(into % (repeat (- width (count %)) 0)))
                   (:measurements sample))))
      (assert (= ["tool" "late"] (get-in changed [:plan :team])))
      (assert (= ["late"] (get-in changed [:plan :credits])))
      (assert (= ["stopped" "active" "active"] (get-in changed [:brief :states])))
      (assert (= (take 2 (get-in recorded [:brief :save-due-ms]))
                 (take 2 (get-in changed [:brief :save-due-ms]))))
      (assert (= (+ clock 300000) (get-in changed [:brief :save-due-ms 2])))
      (assert (empty? (get-in occupied [:plan :credits])))
      (println "PASS original offer, unchanged DDB response, independent branch, spare capacity and deadline"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
