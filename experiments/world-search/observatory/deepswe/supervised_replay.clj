(require '[observatory.allocation :as a] '[observatory.allocation-trace :as trace]
         '[observatory.trace :as t] '[observatory.site :as site] '[search.adapter :as s]
         '[clojure.java.io :as io])
(let [[root checkpoints output] *command-line-args*
      history (t/read-events checkpoints)
      prepared (a/prepare (s/prepare))
      runs (for [[case busy remaining verified]
                 [["next" 0 2 true]
                  ["first" 1 3 false]]]
             (let [events (t/read-events (io/file root case "leases.jsonl"))
                   board (trace/replay prepared events)]
               (assert (= [busy remaining verified]
                          [(count (:busy board)) (:remaining board) (:sealed board)]))
               (println case (count events) :busy (count (:busy board)) :remaining (:remaining board)
                        :sealed (:sealed board) :capacities (mapv :capacity (filter #(= "scheduled" (:action %)) events)))
               events))
      [fresh lost] (doall runs)
      row (fn [title events] {:name title :events (assoc-in events [0 :title] title)})]
  (site/export! output [(row "Shared inference" history)
                        (row "Replacement DDB" fresh) (row "Interrupted DDB" lost)]))
(shutdown-agents)
