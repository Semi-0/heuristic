;; Audience policy is Lain. Identical request and host, different ports.
(require '[observatory.controller :as controller] '[world.primitives :as world]
         '[search.live :as live] '[search.adapter :as search])
(let [program (reduce world/library (live/install (controller/compiler))
                ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
                 "observatory/workspaces.lain" "observatory/portfolio_runner.lain"])
      source "(define readers
                (network [role team]
                  (if (data:equal? role \"writer\") (data:vector \"critic\")
                    (data:exclude team (data:vector role)))))
              (define ask
                (network [s]
                  (define ports (if (data:get s :enabled)
                                  (data:record :peer-readers readers) (data:record)))
                  (data:record :done (dialogue:address ports (data:get s :speaker)
                    (data:get s :team) (data:get s :intent)))))
              (define notify
                (network [actions again]
                  (data:record :routes (data:record \"write\" \"sent\")
                    :handlers (data:record \"sent\" again))))
              (define choose
                (network [s]
                  (define ports (if (data:get s :enabled)
                                  (data:record :with-signal notify) (data:record)))
                  (define result (dialogue:reports ports (data:get s :actions) \"next\"))
                  (data:record :done result)))
              (flow:machine (data:record :next ask :notice choose))"
      query (search/prepare-query (search/open-flow program source) :next)
      reports (search/prepare-query (search/open-flow program source) :notice)
      intent {:op "intent" :type "choice" :choices ["signal" "yield"]}
      input {:intent intent :team ["writer" "critic" "reader"]}]
  (doseq [[sender enabled allowed] [["writer" false nil] ["writer" true ["critic"]]
                                   ["critic" true ["writer" "reader"]]
                                   ["reader" true ["writer" "critic"]] ["critic" false nil]]]
    (assert (= (cond-> intent allowed (assoc :peers allowed))
               (query (assoc input :speaker sender :enabled enabled)))))
  (println "Five audience choices, including restricted, full and absent ports")
  (doseq [enabled [true false] signals [true false]]
    (let [base (cond-> {"write" "draft"} signals (assoc "signal" "send"))
          expected (if (and enabled signals)
                     {:actions (assoc base "sent" "next") :options {:reports {"write" "sent"}}}
                     {:actions base :options {}})]
      (assert (= expected (reports {:actions base :enabled enabled})))))
  (println "Four bindings of reports for a writing team"))
(shutdown-agents)
