;; Author reports are per-decision data. They cannot change the lease
;; shape or the continuation protocol. Run with installed("open") JSON.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[observatory.isolate :as iso]
         '[search.adapter :as search])

(def cfg (json/read-str (slurp (first *command-line-args*)) :key-fn keyword))
(def roles ["north" "west"])
(defn board [i]
  {:capacity 2 :busy 0 :remaining 12 :turn (inc i)
   :roster {:authors roles :goals roles :running [] :withdrawn [] :done [] :repair [] :ready roles}
   :timeline (mapv (fn [id] {:id id :ms id :kind "signal-go" :source "north"}) (range 1 (+ i 2)))})

(defn boundary [prepared]
  (let [lease {:team roles :credits roles :wake-ms 50}
        project (fn [v] (a/proposal! prepared (fn [_] {:plan (assoc lease :brief v)})
                                      {:version 1 :source "ignored"}))
        data {:turn 1 :verified true :status "anything" :credits ["west"] :team []}]
    (assert (= {:version 1 :plan lease :brief data} (project data)))
    (doseq [bad [nil true [] {} {"name" 0} {:a/b "x"} {:n 1.5} {:n 9007199254740992}
                 {:deep {:x true}} {:n [[:hidden]]} {:n :token} {:a "x\ny"}
                 {:s (apply str (repeat 161 "a"))} {:v (vec (range 13))}
                 {:v (vec (repeat 8 (apply str (repeat 150 "a"))))}]]
      (assert (= "Invalid worker brief" (:error (project bad))) bad))
    (println "PASS advisory only, 15 rejected shapes")))

(defn run-plan [prepared tag expr cases]
  (let [pool (iso/pool 1 2)
        body (str "(define north (plan:team (data:vector \"north\")))
                   (define west (plan:team (data:vector \"west\")))
                   (define describe (network [rows b]
                     (data:record :n (data:count rows) :current (data:get b :turn))))
                   (define plan (plan:brief describe " expr "))")]
    (try
      (reduce (fn [state [i [expected ordinary restart]]]
                (let [sample (assoc (or (:callback state) {:source [(:library cfg) body]})
                                    :version (inc i) :allow-restart true :observations (board i))
                      r (a/propose! prepared pool sample)]
                  (println tag i (:brief r) (:reused r) (:resample r) (:restart r)
                           (get-in r [:plan :credits]) (:error r))
                  (flush)
                  (assert (= expected (get-in r [:plan :credits])) r)
                  (assert (= {:current (inc i) :n (if (and (= tag :restart) (>= i 2)) (dec i) i)}
                             (:brief r)))
                  (assert (= [ordinary restart] [(:resample r) (:restart r)]))
                  (when (= 2 i) (assert (false? (:reused r))))
                  (rt/next-author state sample r)))
              {} (map-indexed vector cases))
      (finally (iso/shutdown! pool)))))

(defn endings [p]
  (let [pool (iso/pool 1 4)]
    (try
      (doseq [[tag suffix] [[:end ""] [:bad " :then 17"]]]
        (let [body (str "(define choose (plan:dispatch (data:vector \"north\")))
          (define done (plan:run choose (network [rows b]
            (data:record :plan (choose b) :wake (data:vector)" suffix "))))
          (define plan (plan:brief (plan:always (data:record :ok true)) done))")
              sample {:source [(:library cfg) body] :observations (board 0) :version 1}
              initial (a/propose! p pool sample)
              _ (assert (:continuation initial) initial)
              state (rt/next-author {} sample initial)
              result (a/propose! p pool (assoc (:callback state) :version 2 :observations (board 1)))]
          (println tag (select-keys result [:brief :continuation :error]))
          (assert (not (:continuation result)))
          (if (= tag :end)
            (assert (= [{:ok true} ["north"]] [(:brief result) (get-in result [:plan :credits])]))
            (assert (and (:error result) (not (:plan result)))))))
      (println "PASS terminal and malformed callbacks")
      (finally (iso/shutdown! pool)))))

(try
  (let [p (a/prepare (search/prepare))]
    (boundary p)
    (endings p)
    (run-plan p :transfer "(plan:route (data:get north :open) (plan:always west))"
              [[["north"]] [["west"]] [["west"] true] [["west"] true]])
    (run-plan p :restart "(plan:entry 17
       (plan:run (data:get north :open)
          (network [rows b] (plan:restart 17 (allocation:resample ((data:get west :open) b)))))
       west)" [[["north"]] [["west"] nil 17] [["west"] true] [["west"] true]])
    (println "PASS transfer, restart, resampling, replacement"))
  (finally (shutdown-agents)))
