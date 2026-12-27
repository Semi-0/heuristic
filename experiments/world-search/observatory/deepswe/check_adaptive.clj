;; Change only the observations or a policy argument. All source runs
;; through the production isolated evaluator, never a model or task.
(require '[clojure.java.io :as io] '[clojure.string :as str] '[observatory.isolate :as iso])
(let [body (fn [id] (slurp (io/resource (str "observatory/" id ".lain"))))
      source (str/join "\n" (map body ["allocation" "orders" "outcomes" "flash/width"
                                       "flash/portfolio" "allowance" "front" "foreground_policy"
                                       "adaptive" "deepswe/adaptive_initial"]))
      pool (iso/pool 1 8)
      roles ["north" "south" "east" "west"]
      goals ["a" "a" "a" "a"]
      base {:calls-free 8 :tokens-free 240000 :remaining 8 :busy 0 :capacity 4
            :rejected 0 :refutations 0 :roster {:authors roles :running [] :ready roles
                                               :done [] :repair [] :goals goals :withdrawn []}}
      running (fn [roster ids] (-> roster (assoc :busy (count ids))
                                    (assoc-in [:roster :running] ids)
                                    (update-in [:roster :ready] #(vec (remove (set ids) %)))))
      check (fn [label b expected]
              (let [answer (:answer (iso/pooled-query! pool {:plan source :observations b}))
                    offer (:plan answer)]
                (println label (:team offer) (:credits offer) (:error answer)) (flush)
                (assert (:continuation answer) (pr-str answer))
                (assert (= expected (:credits offer)))
                (assert (= (into (get-in b [:roster :running]) expected) (:team offer)))))
      alt (assoc base :rejected 1)
      full (assoc alt :refutations 2)]
  (try
    (check :single-goal base ["north"])
    (check :different-goals (assoc-in base [:roster :goals] ["a" "b" "a" "c"]) ["north" "south" "west"])
    (check :rejected-author alt ["north" "south"])
    (check :more-refutations full roles)
    (check :changed-priority (assoc-in alt [:roster :ready] ["west" "east" "north"]) ["west" "east"])
    (check :preserve (running alt ["north"]) ["south"])
    (check :hedge-covered (running alt ["north" "south"]) [])
    (check :advisor-does-not-cover-goal (running base ["architect"]) ["north"])
    (check :no-double-invitation (assoc-in (running alt ["north"]) [:roster :ready] ["architect"]) [])
    (check :resample-after-release (running full ["west"]) ["north" "south" "east"])
    (check :narrow (assoc full :tokens-free 59999) ["north"])
    (check :no-funds (assoc full :tokens-free 29999) [])
    (check :remaining (assoc full :remaining 2) ["north" "south"])
    (check :available (assoc full :capacity 2) ["north" "south"])
    (check :one-agent (assoc full :capacity 1) ["north"])
    (check :fewer-calls (assoc full :calls-free 1) ["north"])
    (check :free-again base ["north"])
    (finally (iso/shutdown! pool) (shutdown-agents))))
