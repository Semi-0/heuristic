;; Provider-free checks. Pass portfolio_source.installed("open") as JSON.
(require '[clojure.data.json :as json]
         '[observatory.allocation :as a]
         '[observatory.isolate :as iso]
         '[search.adapter :as search])

(def cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
(def roles ["map" "survey" "draw"])
(def board
  {:roster {:authors roles :goals roles :running [] :ready roles :repair [] :done [] :withdrawn []}
   :capacity 3 :busy 0 :remaining 12
   :timeline [{:kind "signal-go" :source "map" :id 1 :ms 0}]})
(def busy (-> board (assoc :capacity 2 :busy 1)
              (assoc-in [:roster :ready] ["draw" "map"])
              (assoc-in [:roster :running] ["survey"])))
(def signal (update busy :timeline conj {:kind "signal-go" :source "map" :id 2 :ms 5}))

(def literal "(define plan (plan:team (data:vector \"survey\" \"draw\" \"map\")))")
(def constant "(define plan (plan:select (plan:always (data:vector \"survey\" \"draw\" \"map\"))))")
(def reverse-ready
  "(define plan (plan:select (network [rows b] (data:reverse (portfolio:ready b)))))")
(def react
  "(define go (plan:seen (data:record :kind \"signal-go\" :source \"map\")))
   (define pick (plan:when go (plan:always (data:vector \"map\")) (plan:always (data:vector))))
   (define plan (plan:select pick))")
(def nested
  "(define go (plan:seen (data:record :kind \"signal-go\" :source \"map\")))
   (define follow (plan:select (plan:when go
     (plan:always (data:vector \"map\")) (plan:always (data:vector \"draw\")))))
   (define plan (plan:route (plan:dispatch (data:vector \"survey\"))
                  (plan:when go (plan:always follow) (plan:always :stay))))")

(let [prepared (a/prepare (search/prepare))
      pool (iso/pool 1 4)
      offer (fn [body input history]
              (a/propose! prepared pool {:version 1 :source (str (:library cfg) "\n" body)
                                         :observations input :origin history}))
      check (fn [body input history team credits]
              (let [r (offer body input history)]
                (assert (and (:continuation r)
                             (= (:plan r) {:team team :credits credits :wake-ms 30000 :feedback-first true}))
                        [body r])
                (println :offer team credits :reused (:reused r) :resample (:resample r))
                (flush)
                (select-keys r [:plan :resample])))]
  (try
    ;; Literal order is the constant special case, including on a full board.
    (doseq [[input history team grants]
            [[board nil ["survey" "draw" "map"] ["survey" "draw" "map"]]
             [busy [board] ["survey" "draw"] ["draw"]]
             [(assoc busy :capacity 1) [board] ["survey"] []]]]
      (assert (= (check literal input history team grants)
                 (check constant input history team grants))))
    ;; Names come from the current proposal, after a change of capacity and readiness.
    (check reverse-ready board nil (vec (reverse roles)) (vec (reverse roles)))
    (assert (:resample (check reverse-ready busy [board] ["survey" "map"] ["map"])))
    ;; A preexisting label is invisible. Recompute on each new board.
    (check react board nil [] [])
    (check react busy [board] ["survey"] [])
    (check react signal [board] ["survey" "map"] ["map"])
    (check react busy [board] ["survey"] [])
    ;; A transfer consumes its trigger. A second occurrence is a distinct event.
    (check nested board nil ["survey"] ["survey"])
    (assert (not (:resample (check nested signal [board] ["survey" "draw"] ["draw"]))))
    (check nested signal [board signal] ["survey" "draw"] ["draw"])
    (check nested (update signal :timeline conj {:kind "signal-go" :source "map" :id 3 :ms 7})
           [board signal] ["survey" "map"] ["map"])
    (doseq [xs ["\"map\" \"map\"" "\"unknown\""]]
      (let [r (offer (str "(define plan (plan:select (plan:always (data:vector " xs "))))") board nil)]
        (assert (and (:error r) (nil? (:plan r))) r)))
    (println "PASS 16 accepted decisions and 2 invalid rankings")
    (finally (iso/shutdown! pool) (shutdown-agents))))
