;; Real isolated strategy checks. Exercise the exact offer and its callback.
(require '[clojure.java.io :as io] '[clojure.string :as str] '[observatory.isolate :as iso])
(let [body (fn [id] (slurp (io/resource (str "observatory/" id ".lain"))))
      source (str/join "\n" (map body ["allocation" "orders" "outcomes" "flash/width"
                                       "flash/portfolio" "allowance" "front" "foreground_policy"
                                       "deepswe/foreground_initial"]))
      pool (iso/pool 1 8)
      board {:calls-free 2 :tokens-free 60000 :remaining 2 :busy 1 :capacity 2 :rejected 0
             :roster {:authors ["left" "right"] :running ["left"] :ready ["architect"]
                      :done [] :repair [] :goals ["candidate" "candidate"] :withdrawn []}}
      ask (fn [b] (let [answer (:answer (iso/pooled-query! pool {:plan source :observations b}))]
                    (println (:plan answer) (:error answer)) (flush)
                    (assert (:continuation answer)) (:plan answer)))]
  (try
    (let [offer (ask board)]
      (assert (= ["left" "architect"] (:team offer)))
      (assert (= ["architect"] (:credits offer))))
    (doseq [[k v] [[:calls-free 1] [:tokens-free 59999] [:remaining 1] [:capacity 1] [:rejected 1]]]
      (let [offer (ask (assoc board k v))]
        (assert (and (= ["left"] (:team offer)) (empty? (:credits offer))))))
    (let [b (-> board (assoc :busy 0) (assoc-in [:roster :running] []))]
      (assert (empty? (:credits (ask b))))
      (doseq [n [0 1]]
        (let [offer (ask (-> b (assoc :rejected n) (assoc-in [:roster :ready] ["right" "left"])))]
          (assert (= ["right"] (:team offer) (:credits offer))))))
    (finally (iso/shutdown! pool) (shutdown-agents))))
