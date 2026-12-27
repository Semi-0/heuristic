;; Same author ports, arbitrary worker names. Timing is always advisory.
(require '[clojure.data.json :as json] '[observatory.isolate :as iso]
         '[observatory.allocation :as a] '[search.adapter :as search])

(let [authors ["red" "blue"]
      board {:capacity 2 :busy 0 :draining 0 :remaining 12
             :timeline [{:source "session" :kind "open" :ms 0 :id 1}]
             :roster {:authors authors :goals authors :ready authors :running []
                      :done [] :repair [] :withdrawn []}}
      clock {:elapsed-ms 200 :remaining-ms 0 :workers {:red {} :blue {}}}
      sample (assoc-in clock [:workers :blue :last-tool-ms] 0)
      timed (assoc clock :remaining-ms 160)
      measured (assoc-in timed [:workers :author] {:last-model-ms 120})
      estimate "(define fits (plan:within-time
                  (network [rows b] (plan:time b \"author\" :last-model-ms 150)) 40))
                (define plan (plan:select (network [rows b]
                  (if (fits rows b) (data:vector \"red\" \"blue\") (data:vector \"red\")))))"
      fixed "(define plan (plan:team (data:vector \"red\" \"blue\")))"
      choose "(define plan (plan:select (network [rows b]
                (if (= (plan:time b \"blue\" :last-tool-ms 100) 0)
                  (data:vector \"blue\") (data:vector \"red\")))))"
      library (:library (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
      prepared (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      verify (fn [body time expected]
               (let [result (a/propose! prepared pool
                              {:version 1 :source [library body]
                               :observations (cond-> board time (assoc :clock time)
                                               (get-in time [:workers :author])
                                               (assoc-in [:roster :clock-roles] (conj authors "author")))})]
                 (if expected
                   (assert (and (:continuation result)
                                (= expected (get-in result [:plan :credits]))) result)
                   (assert (and (nil? (:plan result)) (:error result)) result))
                 (println (or expected :rejected))
                 (flush)))]
  (try
    (verify fixed nil authors)
    (verify fixed sample authors)
    (verify choose clock ["red"])
    (verify choose sample ["blue"])
    ;; Same policy and same roster of eligible workers, including exact fit.
    (verify estimate timed ["red"])
    (verify estimate measured authors)
    (verify estimate (assoc measured :remaining-ms 159) ["red"])
    (verify fixed (update measured :workers dissoc :red) nil)
    (verify fixed (assoc clock :remaining-ms -1) nil)
    (verify fixed (assoc-in clock [:workers :blue :tool-ms] 201) nil)
    (verify fixed (assoc-in clock [:workers :other] {}) nil)
    (verify fixed (assoc-in clock [:workers :red :secret] 1) nil)
    (println "PASS fixed team, measured zero, absent duration, time reserve and five invalid clocks")
    (finally (iso/shutdown! pool) (shutdown-agents))))
