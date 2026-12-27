;; Feed the same scheduled observations to each isolated author. No ledger,
;; model, shell, executor, or fabricated follow-up observations.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[observatory.allocation-runtime :as rt]
         '[search.adapter :as search])

(defn decode [s] (json/read-str s :key-fn keyword))

(defn evaluate [prepared pool library source boards]
  (loop [author {} remaining boards path []]
    (let [[board & more] remaining
          declaration (if (seq path) (:callback author) {:source [library source]})
          sample (assoc declaration :observations board :version (:turn board) :allow-restart true)
          start (System/nanoTime)
          reply (a/propose! prepared pool sample)
          elapsed (- (System/nanoTime) start)
          row (assoc (select-keys reply [:version :plan :brief :alarm :from-sample :resample
                                         :restart :continuation :error :phases-ns :await-idle])
                     :elapsed-ns elapsed :ready (get-in board [:roster :ready]))
          result (conj path row)]
      (if (and (seq more) (:plan reply) (:continuation reply))
        (recur (rt/next-author author sample reply) more result)
        result))))

(defn expanded [board]
  ;; A new declaration may open the team. A worker awaiting a live tool
  ;; remains unavailable even with idle inference slots.
  (let [roster (:roster board)
        unavailable (set (concat (:running roster) (:withdrawn roster) (:done roster)))
        free? (fn [role]
                (let [times (get-in board [:clock :workers (keyword role)])]
                  (not (or (unavailable role) (:tool-ms times) (:model-ms times)))))]
    (assoc-in board [:roster :ready] (filterv free? (:authors roster)))))

(let [[package input control output] *command-line-args*
      {:keys [library]} (decode (slurp package))
      {:keys [candidate orders]} (decode (slurp input))
      boards (mapv :board orders)
      [prior fault after] boards
      broadened (expanded fault)
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      run (partial evaluate prepared pool library)]
  (try
    (assert (and (= [23 26 29 32 35] (mapv :turn boards))
                 (= ["left" "right" "tool"] (get-in broadened [:roster :ready]))
                 (= ["tool"] (get-in fault [:roster :ready]))
                 (= "invalid-action" (:kind (peek (:timeline fault))))
                 (< 10000 (- (get-in after [:clock :elapsed-ms]) (get-in fault [:clock :elapsed-ms])))))
    (let [control-path (run (slurp control) [prior fault after])
          [before trigger later] control-path
          result (cond-> {:control control-path}
                   (seq candidate)
                   (assoc :recorded (run candidate (subvec boards 1))
                          :expanded (run candidate [broadened])))]
      (spit output (json/write-str result))
      (doseq [[name path] result]
        (println name (mapv #(if (:error %) :error (get-in % [:plan :credits])) path)))
      (assert (and (= (get-in orders [0 :issued]) (get-in before [:plan :credits]))
                   (= ["tool" "architect"] (get-in trigger [:plan :credits]))
                   (:alarm trigger) (:from-sample trigger)
                   (= 10000 (get-in trigger [:plan :wake-ms]))
                   (string? (get-in trigger [:brief :next]))
                   (= ["tool"] (get-in later [:plan :credits]))
                   (nil? (:brief later))) "Unexpected comparison policy"))
    (finally (iso/shutdown! pool) (shutdown-agents))))
