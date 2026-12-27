;; Run against a tree built by stage_revisit.py. The installed arrival
;; assembly JSON and output directory are supplied by the offline check.
(require '[clojure.data.json :as json]
         '[clojure.java.io :as io]
         '[clojure.string :as str]
         '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[observatory.allocation-trace :as ledger]
         '[observatory.isolate :as iso]
         '[observatory.site :as site]
         '[observatory.solve-port :as port]
         '[observatory.trace :as trace]
         '[search.adapter :as search])

(defn fixture [name] (slurp (io/resource (str "observatory/fixtures/" name ".lain"))))
(defn ms [start] (/ (- (System/nanoTime) start) 1e6))
(defn export-order! [out events experiment]
  (assert (= ["W1" "W2" "W3" "W4"] (:roles (first events))))
  (assert (= [[2 "W2"]] (:issued (nth events 2))))
  (site/export! (io/file out "replay.html")
      [{:name "Reopening a layout"
        :events (mapv (fn [{:keys [action] :as event}]
                        (case action
                          "open" (assoc event :title "Reopening a layout"
                                        :scripted (zipmap (:roles event) ["width" "height" "tool" "late"]))
                          "scheduled" (assoc event :experiment experiment)
                          event)) events)}]))

(defn check-order! [config out]
  (let [source (str (str/replace (fixture "expand_layout") "study:explore" "study:revisit")
                    "\n" (fixture "revisit_dispatch"))
        compiler (search/prepare)
        prepared (a/with-offer (a/prepare compiler) compiler (get-in config [:assembly :offer]))
        pool (iso/pool 1 1)
        tape (trace/journal nil nil)
        roles ["left" "right" "tool" "late"]
        offered (atom nil)
        start (System/nanoTime)
        runtime (rt/open! prepared {:roles roles :capacity 2 :remaining 2} :role tape)
        session {:rt runtime
                 :query! (fn [q]
                           (let [answer (:answer (iso/pooled-query! pool q))]
                             (reset! offered (get-in answer [:plan :brief]))
                             (println "isolated proposal" @offered (:error answer))
                             (flush)
                             answer))}
        experiment
        (try
          (let [order (port/schedule! session
                        {:source [(:library config) source] :ready roles
                         :observations {:focus 1 :calls-free 2
                           :clock {:elapsed-ms 0 :remaining-ms 7200000
                                   :workers (zipmap (map keyword roles) (repeat {}))}
                           :roster {:authors roles :goals roles :repair [] :done []}
                           :timeline [{:kind "open" :source "session" :id 1 :ms 0}]}})
                duration (ms start)
                actions (:retained @(:author runtime))]
            (println "order" duration (:status order) (:error order) (:brief order))
            (flush)
            (assert (= "scheduled" (:status order)))
            (assert (= ["right"] (mapv :role (:issued order)) (get-in order [:offer :credits])))
            (assert (= 1 (:idle order)))
            (assert (= {:order [1 0] :changed true :same-answers true :chosen-tells 3 :other-tells 4
                        :pruned 1 :removed 0 :restored 4 :new-tells 0 :new-slices 0} @offered))
            (assert (= ["idle" "active" "idle" "idle"] (get-in order [:brief :states])))
            (assert (= [0 900000 0 0] (get-in order [:brief :save-due-ms])))
            (assert (= 60000 (:wake-ms order)))
            (assert (= [:load :rewrite] (mapv :op actions)))
            (assert (= ["accepted" "right"] ((juxt :status :value) (rt/receive! runtime 5000))))
            {:duration duration :phases-ns (:phases-ns order) :brief @offered
             :monitor (:brief order) :wake-ms (:wake-ms order)
             :actions actions :events (get-in order [:observations :timeline]) :source source})
          (finally
            (iso/shutdown! pool)
            (assert (= "closed" (:status (rt/close! runtime))))))
        events @(:events tape)
        replay (ledger/replay prepared events)
        elapsed (ms start)]
    (assert (= 1 (count (filter #(= "scheduled" (:action %)) events))))
    (assert (and (= 1 (:remaining replay)) (empty? (:busy replay))))
    (spit (io/file out "order.json")
      (json/write-str {:wall-ms elapsed :experiment experiment :events events}))
    (export-order! out events experiment)
    (println "verified" (count events) "events in" elapsed "ms including replay")))

(try
  (let [[config out] *command-line-args*]
    (if (= config "--replay")
      (let [recorded (json/read-str (slurp (io/file out "order.json")) :key-fn keyword)
            ;; Match trace/read-events for the allocation event type.
            events (mapv #(update % :type keyword) (:events recorded))
            experiment (:experiment recorded)
            final (ledger/replay (a/prepare (search/prepare)) events)]
        (assert (and (= 1 (:remaining final)) (empty? (:busy final))))
        (export-order! out events experiment)
        (println "Verified saved ledger and exported" (count events) "events"))
      (check-order! (json/read-str (slurp config) :key-fn keyword) out)))
  (finally (shutdown-agents)))
