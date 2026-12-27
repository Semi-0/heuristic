;; Query only the production isolated evaluator. No tool or inference client.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.isolate :as iso] '[observatory.allocation :as a]
         '[search.adapter :as search])
(let [config (json/read-str (slurp (first *command-line-args*)) :key-fn keyword)
      library (str (:author (a/prepare (search/prepare))) "\n" (:library config) "\n")
      pool (iso/pool 1 8)
      ready ["left" "right" "tool" "late"]
      base {:calls-free 8 :tokens-free 240000 :remaining 8 :busy 0 :capacity 4
            :rejected 0 :refutations 0
            :roster {:authors ready :goals (vec (repeat 4 "candidate"))
                     :running [] :ready ready :done [] :repair [] :withdrawn []}}
      prefix "(define x (agenda:task \"x\" \"left\" (data:vector) \"Isolate cause\"))
              (define y (agenda:task \"y\" \"right\" (data:vector) \"Find a witness\"))
              (define xy (agenda:both x y))
              (define z (agenda:task \"z\" \"tool\" (agenda:ids xy) \"Integrate\"))
              (define xyz (agenda:both xy z))
              (define all (agenda:after xyz \"w\" \"late\" \"Independent check\"))\n"
      evaluate (fn [text board]
                 (let [answer (:answer (iso/pooled-query! pool {:plan (str library text)
                                                              :observations board}))]
                   (when (:error answer) (throw (ex-info (:error answer) {})))
                   (:plan answer)))
      resolve-goals (fn [reports]
                      (evaluate (str prefix "(define accepted (agenda:resolve all " reports "))") base))
      bind (fn [steps reports board]
             (evaluate (str prefix "(define choose (agenda:allocate " steps " (agenda:reported " reports ")))"
                            "(define accepted (choose strategy:observations))"
                            "(define wake-on (data:vector)) (define on-wake (portfolio:repeat choose))") board))
      check (fn [name answer expect]
              (println name answer) (flush)
              (assert (= expect answer) [name expect answer]))
      empty-reports "(data:vector)"
      x-reported "(data:vector \"x\")"
      both "(data:vector \"x\" \"y\")"
      example (subs (:author config) (str/index-of (:author config) ";; Follow")
                    (str/index-of (:author config) "\n\nFor example"))]
  (try
    (doseq [[rejected expected] [[0 ["architect"]] [1 ["architect"]] [2 []]]]
      (check [:bootstrap rejected]
             (:credits (evaluate (:initial config)
                            (-> base (assoc :rejected rejected)
                                (assoc-in [:roster :ready] ["architect"])))) expected))
    (doseq [n (range 5)]
      (let [source (str "(define choose (portfolio:bounded " n "))"
                        "(define accepted (choose strategy:observations))"
                        "(define wake-on (data:vector)) (define on-wake (portfolio:repeat choose))")]
        (check [:authored n] (:credits (evaluate source base)) (vec (take n ready)))))
    (check :example (:credits (evaluate example base)) ["left" "right"])
    (check :associativity (evaluate (str prefix "(define accepted (= xyz (agenda:both x (agenda:both y z))))") base) true)
    (check :identity (evaluate (str prefix "(define accepted (and (= xy (agenda:both (data:vector) xy))"
                                 " (= xy (agenda:both xy (data:vector)))))") base) true)
    (check :priority (:credits (bind "(agenda:both y x)" empty-reports (assoc base :capacity 1))) ["right"])
    (check :one-parent (:credits (bind "all" x-reported base)) ["right"])
    (check :all-parents (:credits (bind "all" both base)) ["tool"])
    (check :complete (:credits (bind "all" "(data:vector \"x\" \"y\" \"z\" \"w\")" base)) [])
    (let [s (resolve-goals "(data:vector \"y\" \"z\" \"w\")")]
      (check :independent (:met s) ["y"])
      (check :reopen (mapv :id (:open s)) ["x"])
      (check :dependent (mapv :id (:blocked s)) ["z" "w"]))
    (check :preserve (select-keys (bind "all" empty-reports
                                    (-> base (assoc :busy 1)
                                        (assoc-in [:roster :ready] ["tool" "right" "late"])
                                        (assoc-in [:roster :running] ["left"]))) [:credits :team])
           {:credits ["right"] :team ["left" "right"]})
    (check :no-room (:credits (bind "all" empty-reports (assoc base :capacity 0))) [])
    (let [source (str prefix "(define choose (agenda:limit all (agenda:reported (data:vector))"
                      " (network [b] (data:get b :width)))) (define accepted (choose strategy:observations))")]
      (doseq [[n expected] [[0 []] [1 ["left"]] [2 ["left" "right"]]]]
        (check [:author-limit n] (:credits (evaluate source (assoc base :width n))) expected)))
    (check :one-role (:credits (bind "(agenda:after x \"redo\" \"left\" \"Run checks\")" x-reported base)) ["left"])
    (check :unknown-role (bind "(agenda:task \"u\" \"stranger\" (data:vector) \"Bad\")" empty-reports base) :invalid)
    (check :foreign-claim (bind "xy" "(data:vector \"out\")" base) :invalid)
    (check :duplicate (bind "(agenda:both x x)" empty-reports base) :invalid)
    (check :out-of-order (bind "(agenda:both z xy)" empty-reports base) :invalid)
    (check :self (bind "(agenda:task \"u\" \"left\" (data:vector \"u\") \"Cycle\")" empty-reports base) :invalid)
    (finally (iso/shutdown! pool) (shutdown-agents))))
