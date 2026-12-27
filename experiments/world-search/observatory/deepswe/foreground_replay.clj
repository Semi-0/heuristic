;; Publish aggregate clocks and redacted events only. Every ledger must
;; independently reproduce the terminal allocation before export.
(require '[clojure.java.io :as io] '[clojure.string :as str] '[clojure.data.json :as json]
         '[observatory.trace :as t] '[observatory.allocation :as a]
         '[observatory.allocation-trace :as trace] '[search.adapter :as s]
         '[observatory.site :as site])
(let [[folder] *command-line-args*
      report (json/read-str (slurp (io/file folder "audit.json")) :key-fn keyword)
      machine (a/prepare (s/prepare))
      read-events (fn [file]
                    (let [events (t/read-events file)]
                      (assert (= (range (count events)) (map :seq events)))
                      (assert (apply <= (map :ms events)))
                      events))
      views (fn [[id title]]
              (let [dir (name id)
                    row (get report id)
                    led (read-events (io/file folder dir "leases.jsonl"))
                    contexts (filter #(str/ends-with? (.getName %) "-context.jsonl")
                                     (file-seq (io/file folder dir "replay")))
                    _ (assert (= 1 (count contexts)))
                    packets (read-events (first contexts))
                    board (trace/replay machine led)]
                (assert (and (:sealed board) (empty? (:busy board))
                             (= (:slots row) (:idle (last led)))
                             (= (:calls row) (- 5 (:remaining board)) (count (filter :packet packets)))
                             (= 1 (count (filter #(= "verified" (:action %)) packets)))
                             (= (:rejected row) (count (filter #(= "invalid" (:action %)) led)))))
                (println title "idle" (:idle (last led)) "remaining" (:remaining board))
                [{:name (str dir "-grants") :events (assoc-in led [0 :title] title)}
                 {:name (str dir "-evidence") :events (assoc-in packets [0 :title] (str title " evidence"))}]))
      clock (fn [id key] (if key (Math/round (* 1000.0 (double (get-in report [id key])))) 0))
      phases (mapv
              (fn [i [from to label detail]]
                (let [elapsed #(clock % to)
                      delta #(- (elapsed %) (clock % from))]
                  (assert (every? pos? (map delta [:serial :parallel])))
                  (cond-> {:seq i :type "phase" :label label :detail detail
                           :ms (elapsed :parallel) :duration (delta :parallel)
                           :baseline (elapsed :serial) :prior (delta :serial)}
                    (zero? i) (assoc :title "Time to proof" :mode "Offline"
                                     :series ["Architect first" "Worker first"]
                                     :note "Scripted arithmetic · Same 4 s author and 2 s worker delays. W1 advises. W2 and W3 solve."))))
              (range)
              [[nil :first "First worker request" "Includes interpreter startup, allocation and any earlier author call."]
               [:first :proof "Verified answer" "The worker can finish while the author is still running. All three premises must hold."]
               [:proof :wall "Final release" "The owner waits for every outstanding charge and closes the interpreter."]])]
  (site/export! (io/file folder "replay.html")
    (into [{:name "clocks" :events phases}]
          (mapcat views [[:parallel "Worker first"] [:serial "Architect first"]
                         [:reject "Rejected rule and repair"] [:revise "Revised team"]
                         [:single "One slot"] [:overlap "Late author"]]))))
(shutdown-agents)
