;; Feed one accepted receipt at a time to the installed portfolio. No
;; inference, tools or fake timing. The control removes only the opt-in.
(require '[clojure.java.io :as io] '[clojure.string :as str]
         '[observatory.swe.bridge :as bridge] '[observatory.controller :as controller]
         '[world.primitives :as world] '[search.live :as live] '[search.adapter :as search]
         '[propagators.compiler-2.session.host :as host])

(defn exercise [program mode]
  (let [owner (live/open! program)
        run 'portfolio:active
        state #(live/state owner run)
        targets (fn [c]
                  (mapv (fn [r] [r (get-in c [:machine :waiting (:ticket r) :state :request :target])])
                        (search/requests c)))
        tickets (atom #{})
        post (fn [actor op value & [fields]]
               (let [c (state)
                     batch (targets c)
                     [item & others] (filter #(= actor (:id (second %))) batch)
                     [r {:keys [instruction]}] item]
                 (assert (and r (empty? others) (= op (:op instruction))
                              (every? (fn [[k v]] (= v (get instruction k))) fields)
                              (apply distinct? (map #(get-in % [1 :id]) batch))
                              (not (@tickets (:ticket r)))
                              (#'bridge/effect-value? c r value))
                         [mode actor op fields (mapv second batch)])
                 (swap! tickets conj (:ticket r))
                 (live/submit! owner run (assoc r :value value))))
        all ["left" "right" "tool" "late"]
        protected ["left" "right" "late"]
        good (apply str (repeat 64 "b"))
        bad (apply str (repeat 64 "a"))
        arrive #(post "inference" "arrival" %)
        offer (fn [role patch] (arrive role) (post role "intent" "submit") (post role "snapshot" patch))
        fail (fn [role]
               (post role "check" false {:digest bad})
               (post role "refuted" true {:digest bad :supports 1}))
        finish (fn [role]
                 (post role "check" true {:digest good})
                 (post role "retain" true)
                 (post role "publish" true)
                 (assert (and (= :completed (get-in (state) [:machine :status]))
                              (empty? (targets (state)))) mode))]
    (try
      (post "collector" "base" true)
      (post "collector" "split" "dialogue")
      (post "order" "order" 1 {:purpose "author"})
      (arrive "architect")
      (post "architect" "opening" "")
      (post "order" "order" (if (= mode :last) 2 3) {:purpose "revision"})
      (arrive "left")
      (post "left" "intent" "yield")
      (post "order" "order" -2 {:purpose "followup" :ready all})
      (arrive "tool")
      (case mode
        (:default :submit :last)
        (do
          (when (= mode :default) (post "order" "order" 0 {:ready all}))
          (post "tool" "intent" "submit")
          (post "tool" "snapshot" good)
          (finish "tool"))

        (:duplicate :failed :empty)
        (do
          (post "tool" "intent" "submit")
          (post "tool" "snapshot" (if (= mode :empty) "empty" bad))
          (when-not (= mode :empty) (fail "tool"))
          (post "order" "order" -2 {:purpose (if (= mode :empty) "followup" "repair")
                                    :ready ["tool" "left" "right" "late"]})
          (if (= mode :duplicate)
            (do (offer "right" bad)
                (post "right" "pruned" true {:digest bad})
                (post "order" "order" 1 {:purpose "followup"})
                (offer "late" good)
                (finish "late"))
            (do (offer "right" good) (finish "right"))))

        (:chain :signal :nonzero :missing :refute :peer)
        (let [shared (= mode :signal)]
          (post "tool" "intent" (if shared "@share+submit" "inspect+submit"))
          (post "order" "order" 0 {:purpose "followup" :ready protected})
          (when shared
            (post "order" "order" 0 {:purpose "followup" :ready protected}))
          (if (= mode :peer)
            (do (offer "right" good) (finish "right"))
            (do
              (post "tool" "shell" (if (= mode :nonzero) 1 0)
                    {:readers (if shared all ["tool"])})
              (case mode
                (:chain :signal) (do (post "tool" "snapshot" good) (finish "tool"))
                (:nonzero :missing :refute)
                (do
                  (when (= mode :missing) (post "tool" "snapshot" "empty"))
                  (when (= mode :refute)
                    (post "tool" "snapshot" bad)
                    (fail "tool"))
                  (post "order" "order" 0 {:purpose (if (= mode :refute) "repair" "followup")})
                  (offer "right" good)
                  (finish "right"))))))

        (:shell :timed :revise :leave :repeated)
        (do
          (post "tool" "intent" (case mode :leave "leave" :revise "revise" "inspect"))
          (post "order" "order" (case mode :timed "timed" :repeated -2 0)
                {:purpose "followup" :ready protected})
          (when (= mode :timed) (post "order" "grants" 0))
          (case mode
            :revise (post "order" "order" 0 {:purpose "revision" :author "tool" :ready all})
            :leave (post "order" "order" 0 {:purpose "followup" :ready protected})
            :repeated nil
            (do (post "tool" "shell" 0 {:readers ["tool"]})
                (post "order" "order" 0 {:purpose "followup"})))
          (offer "right" good)
          (finish "right")))
      (println mode (count @tickets) "unique receipts")
      (flush)
      (finally (host/close! owner)))))

(let [shared (reduce world/library (live/install (controller/compiler))
               ["search/receive.lain" "search/runner.lain" "observatory/effects.lain"
                "observatory/workspaces.lain" "observatory/portfolio_runner.lain"])
      path "observatory/deepswe/open.lain"
      installed (slurp (io/resource path))
      default (str/replace installed "(dialogue:verify-first ports)" "ports")
      current (world/source shared path installed)]
  (try
    (assert (not= installed default))
    (exercise (world/source shared path default) :default)
    (doseq [mode [:chain :signal :nonzero :missing :refute :peer
                  :submit :last :failed :duplicate :empty :shell :timed :revise :leave :repeated]]
      (exercise current mode))
    (finally (shutdown-agents))))
