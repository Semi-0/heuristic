;; Reproduce the failed decision. Only isolated evaluations, no live
;; model requests or workspaces. Subsequent boards are explicit fixtures.
(require '[clojure.data.json :as json] '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso] '[search.adapter :as search])
(let [[config history] *command-line-args*
      library (:library (json/read-str (slurp config) :key-fn keyword))
      events (map #(json/read-str % :key-fn keyword) (str/split-lines (slurp history)))
      orders (rest (filter #(= "order" (:kind %)) events))
      [lib original] (a/recorded-source library (first orders))
      decisions (mapv :decision orders)
      prior (->> (butlast decisions) (remove :resample) (mapv :observations))
      b (:observations (last decisions))
      fixed (str/replace original "(data:includes? running \"architect\")"
                                   "(data:empty? (data:exclude (data:vector \"architect\") running))")
      template (slurp (io/resource "observatory/deepswe/reactive.lain"))
      free (-> b (assoc-in [:roster :running] []) (assoc :busy 0)
               (assoc-in [:roster :consultants] ["architect"]))
      signal (fn [board source kind] (update board :timeline conj
                                      {:source source :kind kind :id 4 :ms 27000}))
      answers ["right" "tool" "late"]
      pool (iso/pool 1 8)
      prepared (a/prepare (search/prepare))
      sample (fn [name program board expected]
               (let [r (a/propose! prepared pool {:version (:turn board) :source [lib program]
                                                    :origin prior :observations board})]
                 (println name (select-keys r [:error :plan :resample :alarm]))
                 (flush)
                 (if expected
                   (assert (and (:continuation r) (= expected (get-in r [:plan :credits]))) name)
                   (assert (and (= (:error (last decisions)) (:error r)) (nil? (:plan r))) name))
                 r))]
  (try
    (assert (= "invalid" (:status (last decisions))))
    (assert (= (str/replace (str/replace template "ON-REPORT" "false") "QUESTION"
                 (get-in (some :brief decisions) [:question])) fixed))
    (sample :actual original b nil)
    (let [r (sample :corrected fixed b ["left"])]
      (assert (and (:alarm r) (:resample r)
                   (= ["architect" "left"] (get-in r [:plan :team]))
                   (< 0 (get-in r [:plan :wake-ms]) (:wake-ms (last (butlast decisions)))))))
    (sample :open (str/replace fixed "(or false (not waiting))" "(or true (not waiting))") b answers)
    (sample :cut fixed (signal free "architect" "cut-action") answers)
    (sample :single fixed (signal free "architect" "signal-blue") ["tool"])
    (sample :parallel fixed (signal free "architect" "signal-all") answers)
    (sample :yield fixed free answers)
    (sample :foreign fixed (signal b "tool" "signal-blue") ["left"])
    (finally (iso/shutdown! pool) (shutdown-agents))))
