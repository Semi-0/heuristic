(ns observatory.allocation-trace
  "A public projection of the trusted ledger. Neither source nor replies enter it."
  (:require [observatory.allocation :as a]))

(defn- aliases [roles]
  (zipmap roles (map #(str "W" (inc %)) (range))))

(defn- signals [observations]
  (into {} (filter (fn [[_ n]] (and (integer? n) (<= 0 n 9007199254740991))))
        (select-keys observations [:waiting :progress :uncertain :backjumps
                                   :tokens-free :tokens-held :tokens-spent :calls-free])))

(defn project [action {:keys [roles capacity version remaining busy draining ready protected offer] :as board}
               {:keys [issued cancel waiting]} input]
  (let [alias (aliases roles)
        names #(mapv alias %)
        token (fn [[v role]] [v (alias role)])
        order (fn [plan] (cond-> {:team (names (:team plan)) :credits (names (:credits plan))
                                  :wake-ms (:wake-ms plan)}
                           (contains? plan :feedback-first) (assoc :feedback-first (:feedback-first plan))
                           (:coverage plan) (assoc :coverage (names (:coverage plan)))))]
    (cond-> {:action action :version version :capacity capacity :remaining remaining
             :busy (mapv (comp token :request) busy) :draining (mapv token draining)
             :idle (- capacity (count busy)) :protected (names protected) :ready (names ready)
             :issued (mapv (comp token :request) issued) :cancel (mapv token cancel)
             :waiting (names (if (#{"wake" "stale" "invalid" "unconfirmed"} action) (:waiting board) waiting))}
      (seq (:unconfirmed board)) (assoc :unconfirmed (mapv token (:unconfirmed board)))
      (:provider board) (assoc :provider (:provider board) :ceiling (:ceiling board))
      (and (= "observed" action) (pos? (:queued-count input 0))) (assoc :queued-count (:queued-count input))
      ;; A withdrawn request may hold the same role as a newly eligible
      ;; ticket. Replay needs its eligibility before physical filtering.
      (and (= "observed" action) (seq (:unconfirmed board)) (:eligible input)
           (not= ready (:eligible input))) (assoc :eligible (names (:eligible input)))
      (and (= "observed" action) (:consume board)) (assoc :consume true)
      (and (= "observed" action) (:covered board)) (assoc :covered true)
      (and (= "observed" action) (:stranded board)) (assoc :stranded true)
      (seq (:withdrawn board)) (assoc :withdrawn (names (:withdrawn board)))
      (:sealed board) (assoc :sealed true)
      (= "verified" action) (merge (select-keys input [:premise-count :proof-version]))
      (= "open" action) (assoc :title "Worker allocation" :mode "allocation" :roles (names roles))
      offer (assoc :offer (order offer))
      (= "scheduled" action) (assoc :proposal (order (:plan input))
                                   :wake (boolean (:wake input))
                                   :signals (signals (:observations input)))
      (#{"retired" "accepted" "unconfirmed" "confirmed"} action) (assoc :receipt (token input)))))

(defn replay
  "Check every transition in the redacted journal using only the trusted Lain
   queries. Rejected proposals are inert. Their contents remain private."
  [prepared events]
  (when-not (= "open" (:action (first events))) (throw (ex-info "Missing initial ledger" {})))
  (reduce
    (fn [board [index {:keys [action receipt proposal ready protected seq] :as event}]]
      (let [board (if (#{"scheduled" "continued"} action)
                    (a/with-provider prepared board (:provider event)) board)
            result (case action
                     "open" (when-not board
                              {:board (assoc (select-keys event [:roles :capacity :remaining :version
                                                                 :ready :protected]) :busy [] :draining [] :withdrawn [] :unconfirmed [] :sealed false)})
                     "scheduled" (a/decide prepared board {:version (:version board) :plan proposal})
                     "observed" {:board ((:observe prepared) {:board board :ready (:eligible event ready)
                                                              :protected protected
                                                              :queued-count (:queued-count event 0)
                                                              :withdrawn (:withdrawn event [])})}
                     "continued" (a/continue-turns prepared board)
                     ("accepted" "retired") ((:arrive prepared) {:board board :request receipt})
                     "unconfirmed" ((:lost prepared) {:board board :request receipt})
                     "confirmed" ((:confirm prepared) {:board board :request receipt})
                     "verified" ((:replay-verdict prepared) {:board board})
                     ("wake" "stale" "invalid") {:board board}
                     nil)
            next-board (:board result)]
        (when-not (and (= seq index) (= :allocation (:type event)) next-board
                       (case action
                         "observed" (and (nat-int? (:queued-count event 0))
                                         (<= (:queued-count event 0) (count (:busy board))))
                         ("scheduled" "accepted" "retired" "unconfirmed") (= action (:status result))
                         "verified" (and (= action (:status result))
                                         (nat-int? (:premise-count event)) (nat-int? (:proof-version event)))
                         "confirmed" (= "retired" (:status result))
                         true)
                       (= (dissoc event :type :views :ms :seq)
                          (project action next-board result
                                   (or receipt (when (= "verified" action) event)
                                       {:plan proposal :wake (:wake event) :queued-count (:queued-count event 0)
                                        :eligible (:eligible event ready)
                                                :observations (:signals event)}))))
          (throw (ex-info "Allocation replay diverged" {:seq seq})))
        next-board))
    nil (map-indexed vector events)))
