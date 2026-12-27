;; Synthetic evaluator replies exercise admission and recovery on the
;; ordinary Lain lease machine. No model or task tools.
(require '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt]
         '[observatory.solve-port :as port]
         '[search.adapter :as search])

(let [roles ["east"]
      prepared (a/prepare (search/prepare))
      runtime (rt/open! prepared {:roles roles :capacity 1 :remaining 3}
                (fn [_] (throw (ex-info "Unexpected grant" {}))) nil)
      inputs (atom [])
      offer {:team [] :credits [] :wake-ms 500}
      guard (fn [n] {:plan (assoc offer :rescue n) :continuation true :retained []})
      reply (atom (guard 0))
      state {:rt runtime :rescue (atom nil) :query! (fn [q] (swap! inputs conj q) @reply)}
      board {:roster {:authors roles} :timeline [{:kind "open" :source "session" :ms 0 :id 1}]}
      order #(port/schedule! state (merge {:observations board :ready roles} %))
      blocked #(try (order %) false (catch clojure.lang.ExceptionInfo _ true))
      fail {:error "Synthetic invalid wake"}
      proposal {:source "(define plan :example)"}]
  (try
    (assert (and (blocked {:recover true}) (blocked {:observations (assoc board :resume-at 0)})))
    (doseq [label [-1 65536 nil true 0.1 "0" {}]]
      (reset! reply (guard label))
      (assert (= "invalid" (:status (order proposal))))
      (assert (nil? @(:rescue state))))
    (reset! reply (dissoc (guard 1) :continuation))
    (assert (= "invalid" (:status (order proposal))))
    (reset! reply (guard 65535))
    (assert (= 65535 (:rescue (order proposal))))
    (assert (blocked {:recover true}))
    ;; A rejected revision cannot displace the current program or arm a
    ;; new handler. The subsequent wake sees the original observation.
    (reset! reply (assoc-in (guard 2) [:plan :team] ["unknown"]))
    (assert (= "invalid" (:status (order {:source "other"}))))
    (assert (= 65535 (:label @(:rescue state))))
    (reset! reply fail)
    (assert (= 65535 (:recoverable (order {}))))
    (assert (seq (:origin (last @inputs))))
    (assert (and (blocked {}) (blocked (assoc proposal :recover true))))
    (reset! reply {:plan offer :continuation true})
    (let [result (order {:recover true})
          {:keys [observations prior origin]} (last @inputs)]
      (assert (= "scheduled" (:status result)))
      (assert (= 65535 (:resume-at observations) (:reentry result)))
      (assert (and (nil? origin) (= [] prior) (= 3 (:remaining result))))
      (assert (= [observations] (get-in @(:author runtime) [:callback :origin]))))
    (assert (blocked {:recover true}))
    (reset! reply fail)
    (assert (not (contains? (order {}) :recoverable)))
    ;; A failed alternate cannot recursively invoke itself.
    (reset! reply (guard 0))
    (assert (= 0 (:rescue (order proposal))))
    (reset! reply fail)
    (assert (= 0 (:recoverable (order {}))))
    (let [bad (order {:recover true})]
      (assert (and (= "invalid" (:status bad)) (= 0 (:reentry bad))
                   (not (contains? bad :recoverable)) (blocked {:recover true}))))
    (assert (= 3 (:remaining @(:board runtime))))
    (println "Rescue admission, retained state, revision isolation, one-shot recovery and budget passed")
    (finally (rt/close! runtime) (shutdown-agents))))
