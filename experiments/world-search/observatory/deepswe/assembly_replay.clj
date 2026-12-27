;; Only redacted projections leave the private task directory.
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
      clock (fn [id key] (if key (Math/round (* 1000.0 (double (get-in report [id :times key])))) 0))
      views (fn [[id title]]
              (let [dir (name id)
                    row (get report id)
                    task (io/file folder dir "ddb" "task")
                    work (read-events (io/file folder "view" (str dir ".jsonl")))
                    led (read-events (io/file task "leases.jsonl"))
                    contexts (filter #(str/ends-with? (.getName %) "-context.jsonl")
                                     (file-seq (io/file task "replay")))
                    _ (assert (= 1 (count contexts)))
                    packets (read-events (first contexts))
                    board (trace/replay machine led)
                    proof (filter #(= "verified" (:action %)) work)]
                (assert (and (:sealed board) (empty? (:busy board))
                             (= 4 (:idle (last led)))
                             (= (:calls row) (- 4 (:remaining board)) (count (filter :packet packets)))
                             (= 1 (count (filter #(= "verified" (:action %)) packets)) (count proof))
                             (= (:held row) (:held (first proof))) (pos? (:held row))
                             (= (:ms (first proof)) (clock id :proof))
                             (= (:ms (last work)) (clock id :wall))
                             (= 1 (:grade row) (:grade (last work)))))
                (println title "idle" (:idle (last led)) "remaining" (:remaining board))
                [{:name dir :events work}
                 {:name (str dir "-grants") :events (assoc-in led [0 :title] (str title " grants"))}
                 {:name (str dir "-evidence") :events (assoc-in packets [0 :title] (str title " evidence"))}]))
      phases (mapv
              (fn [i [from to label detail]]
                (let [elapsed #(clock % to)
                      delta #(- (elapsed %) (clock % from))]
                  (assert (every? pos? (map delta [:late :revise])))
                  (cond-> {:seq i :type "phase" :label label :detail detail
                           :ms (elapsed :revise) :duration (delta :revise)
                           :baseline (elapsed :late) :prior (delta :late)}
                    (zero? i) (assoc :title "Two Git handoffs" :mode "Offline"
                                     :series ["Late author" "Revised team"]
                                     :note "Scripted order of replies · Same binary patch. These clocks show different paths through one policy."))))
              (range)
              [[nil :worker "First worker" "Includes disk setup, interpreter startup and opening the team."]
               [:worker :author "Author request" "The first worker still holds a grant when the author starts."]
               [:author :tool "First tool" "A new peer starts after the revision. In the late case the original worker continues."]
               [:tool :proof "Handoff proof" "Observe the private edit, check the committed patch and promote the winner."]
               [:proof :submitted "Submission" "Retire the late reply and hand the patch to the supervisor."]
               [:submitted :removed "Collection" "Collect the 215-byte patch and remove the final workspace."]
               [:removed :wall "Independent grade" "A fresh verifier checks the bytes. The last interval includes disk release."]])]
  (site/export! (io/file folder "replay.html")
    (into [{:name "clocks" :events phases}]
          (mapcat views [[:revise "Revised team"] [:late "Late author"]]))))
(shutdown-agents)
