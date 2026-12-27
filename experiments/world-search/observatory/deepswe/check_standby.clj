;; Change one authored combinator on the actual dispatch board. Use the
;; archived observations before any of the three live replies were delivered.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[clojure.string :as string] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))
(let [[spec events output] *command-line-args*
      {:keys [library program]} (decode (slurp spec))
      original (string/replace program "(step:on-review-timeout \"late\" try-late advance)" "advance")
      orders (with-open [r (io/reader events)]
               (into [] (comp (map decode) (filter #(= "order" (:kind %)))
                              (filter #(= "scheduled" (get-in % [:decision :status])))) (line-seq r)))
      [entry _ reject expiry] (rest orders)
      before (:decision reject)
      transfer (:decision expiry)
      _ (assert (and (not= original program) (= program (:source entry))
                     (= ["architect" "tool"] (mapv :role (:issued before)))
                     (= ["late"] (mapv :role (:issued transfer)))
                     (= ["architect" "tool"] (get-in transfer [:observations :roster :running]))
                     (= "timer" (:kind (peek (get-in transfer [:observations :timeline]))))))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      decide (fn [source input]
               (let [board (:observations input)
                     response (a/propose! prepared pool
                                {:source [library source] :origin [(get-in entry [:decision :observations])]
                                 :allow-restart true :observations board :version (:turn board)})]
                 (assert (and (:resample response) (:plan response)) (:error response))
                 (decode (json/write-str (select-keys response [:plan :brief])))))
      captured (fn [d] {:plan (:offer d) :brief (:brief d)})]
  (try
    (let [first-offer (decide original before)
          actual (decide program transfer)
          without (decide original transfer)
          evidence {:rejection first-offer :actual actual :without-timeout without}]
      (spit output (json/write-str evidence))
      (assert (= first-offer (captured before)))
      (assert (= actual (captured transfer)))
      (assert (= ["tool" "late"] (get-in actual [:plan :team])))
      (assert (= ["late"] (get-in actual [:plan :credits])))
      (assert (= ["tool"] (get-in without [:plan :team])))
      (assert (empty? (get-in without [:plan :credits])))
      (assert (= ["stopped" "active" "idle"] (get-in without [:brief :states])))
      (assert (= (take 2 (get-in without [:brief :save-due-ms]))
                 (take 2 (get-in actual [:brief :save-due-ms]))))
      (println "PASS identical response to rejection, same timeout board, standby grant only with edit"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
