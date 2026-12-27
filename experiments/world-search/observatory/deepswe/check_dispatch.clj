;; Same callback and source under changing observations. Compare the
;; default specialization against the independently composed general policy.
(require '[clojure.data.json :as json] '[observatory.allocation :as a]
         '[observatory.isolate :as iso] '[search.adapter :as search])

(defn offer [team credits]
  {:team team :credits credits :feedback-first true :wake-ms 30000})

(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      library (str (:author (a/prepare (search/prepare))) "\n" (:library config) "\n")
      pool (iso/pool 1 8)
      authors ["north" "west" "east" "south"]
      board (fn [n ready running]
              {:capacity n :busy (count running) :remaining 12
               :roster {:authors authors :goals ["a" "b" "c" "d"] :ready ready
                        :running running :done [] :repair [] :withdrawn []}})
      base (board 4 authors [])
      compare-on
      (fn [tasks reports cases]
        (let [source (str library
                       "(define x (agenda:task \"x\" \"east\" (data:vector) \"probe\"))
                        (define y (agenda:task \"y\" \"north\" (data:vector) \"check\"))
                        (define z (agenda:task \"z\" \"east\" (data:vector) \"repeat\"))
                        (define probes (agenda:both x (agenda:both y z)))
                        (define join (agenda:after probes \"w\" \"west\" \"combine\"))
                        (define tasks " tasks ")
                        (define reports " reports ")
                        (define a (agenda:fixed tasks reports))
                        (define b (agenda:allocate tasks (agenda:reported reports)))
                        (define pair (network [snapshot]
                          (data:record :fixed (a snapshot) :general (b snapshot))))
                        (define accepted (pair strategy:observations))
                        (define on-wake (portfolio:repeat pair))
                        (define wake-on (data:vector))")]
          (doseq [[i [label snapshot expected]] (map-indexed vector cases)]
            (let [request (cond-> {:plan source :observations snapshot :allow-resample true}
                            (pos? i) (assoc :origin [(second (first cases))]))
                  {answer :answer n :use} (iso/pooled-query! pool request)]
              (assert (= {:fixed expected :general expected} (:plan answer)) [label answer])
              (assert (and (:continuation answer)
                           (or (zero? i) (and (:resample answer) (= (:reused answer) (> n 1)))))
                      [label answer n])
              (println label (:plan answer)) (flush)))))]
  (try
    (compare-on "join" "(data:vector)"
      [[:priority base (offer ["east" "north"] ["east" "north"])]
       [:single (assoc base :capacity 1) (offer ["east"] ["east"])]
       [:none (assoc base :capacity 0) (offer [] [])]
       [:busy (board 2 ["west" "north"] ["south"]) (offer ["south" "north"] ["north"])]
       [:shrink (board 1 ["east"] ["south" "north"]) (offer ["south" "north"] [])]
       [:review (assoc (board 2 ["east"] ["north"]) :reviewing 1)
        {:team ["north"] :credits [] :wake-ms 30000}]
       [:removed (-> base (assoc-in [:roster :authors] ["north" "east" "south"])
                          (assoc-in [:roster :goals] ["a" "c" "d"])
                          (assoc-in [:roster :ready] ["east"])) :invalid]
       [:released (board 1 ["north" "east"] []) (offer ["east"] ["east"])]
       [:rebuilt (board 3 ["west" "north"] ["east"]) (offer ["east" "north"] ["north"])]])
    (compare-on "join" "(data:vector \"x\" \"y\" \"z\")"
                [[:join base (offer ["west"] ["west"])]])
    (compare-on "join" "(data:vector \"y\" \"z\" \"w\")"
                [[:retract base (offer ["east"] ["east"])]])
    (compare-on "(data:vector)" "(data:vector)" [[:empty base (offer [] [])]])
    (compare-on "(agenda:both x x)" "(data:vector)" [[:duplicate base :invalid]])
    (compare-on "join" "(data:vector \"unknown\")" [[:unknown base :invalid]])
    (finally (iso/shutdown! pool) (shutdown-agents))))
