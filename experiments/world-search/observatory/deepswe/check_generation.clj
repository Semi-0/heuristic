;; Sample alternate Lain policies against saved observations. No requests,
;; tool calls or current provider state are needed for these checks.
(require '[clojure.data.json :as json] '[clojure.string :as str]
         '[observatory.allocation :as a] '[observatory.isolate :as iso]
         '[observatory.worker :as worker] '[search.adapter :as search])
(let [[config journal] *command-line-args*
      library (:library (json/read-str (slurp config) :key-fn keyword))
      events (mapv #(json/read-str % :key-fn keyword) (str/split-lines (slurp journal)))
      of (fn [k] (filter #(and (= k (:kind %)) (= "tool" (:role %))) events))
      [b0 b1 b2] (map #(get-in % [:decision :observations])
                      (rest (filter #(= "order" (:kind %)) events)))
      counts (mapv (fn [context reply]
                     (assert (= (:request context) (:request reply)))
                     {:cap (get-in context [:projection :reserve])
                      :completion (get-in reply [:usage :completion_tokens])
                      :reasoning (get-in reply [:usage :completion_tokens_details :reasoning_tokens])})
                   (of "context") (of "model_reply"))
      tool "tool"
      cut (merge (get-in b1 [:timeline 1]) (first counts))
      fresh (merge (get-in b2 [:timeline 2]) (second counts))
      bounds #(assoc % :output-min 256 :output-max 4096)
      open (bounds b0)
      one (assoc-in (bounds b1) [:timeline 1] cut)
      two (assoc-in (assoc-in (bounds b2) [:timeline 1] cut) [:timeline 2] fresh)
      busy (-> one (assoc :busy 1)
               (assoc-in [:roster :ready] ["left" "right" "late"])
               (assoc-in [:roster :running] [tool]))
      foreign (assoc-in one [:timeline 1 :source] "left")
      fixed #(assoc % :output-fixed 2048)
      team ["tool" "late"]
      src "(define base (plan:team (data:vector \"tool\" \"late\")))
           (define peer (plan:map-offers (generation:for \"late\" (plan:always 600)) base))
           (define choose (network [row b]
             (data:get (data:record true (data:get b :output-max) false 768)
                       (= (data:get row :reasoning) (data:get row :cap)))))
           (define plan (generation:after-cut \"tool\" choose peer))"
      fixed-src (str/replace src "choose peer" "choose base")
      prep (a/prepare (search/prepare))
      pool (iso/pool 1 8)
      sample (fn [label code b prior credits expected]
               (let [r (a/propose! prep pool {:version (:turn b) :observations b
                                              :origin prior :source [library code]})
                     caps (into {} (map (juxt :role :tokens) (:outputs r)))]
                 (println label (:error r) (get-in r [:plan :credits]) caps :resample (:resample r))
                 (flush)
                 (assert (and (:continuation r) (= credits (get-in r [:plan :credits]))
                              (= expected caps)) label)
                 r))
      peer {"late" 600}
      high (assoc peer "tool" 4096)]
  (try
    (assert (and (= ["cut-action" "cut-action"] (mapv :kind [cut fresh]))
                 (every? #(= 2048 (:cap %) (:completion %) (:reasoning %)) [cut fresh])))
    (doseq [bad [(assoc cut :cap 131072) (assoc cut :completion 2049) (assoc cut :reasoning -1)
                 (assoc cut :reasoning 2049) (assoc cut :completion true) (dissoc cut :cap)
                 (assoc cut :kind "signal-cut") (assoc cut :exit 0) (assoc cut :text "private")]]
      (assert (try (#'worker/event-source bad) false (catch clojure.lang.ExceptionInfo _ true))))
    (sample :opening src open nil team peer)
    (sample :foreign src foreign [open] team peer)
    (sample :fixed fixed-src (fixed (assoc-in b1 [:timeline 1] cut)) [(fixed b0)] team {})
    (sample :reasoning src one [open] team high)
    (sample :repeat src one [open one] team peer)
    (sample :next-cut src two [open one] team high)
    (sample :partial src (assoc-in one [:timeline 1 :reasoning] 2000) [open] team (assoc peer tool 768))
    (sample :deferred src busy [open] ["late"] peer)
    (sample :return src one [open busy] team high)
    (sample :evicted src (assoc one :timeline [{:source "session" :kind "timer" :id 12 :ms 70000}])
            [open busy] team high)
    (sample :after-return src one [open busy one] team peer)
    (sample :newest src (assoc-in (assoc two :remaining 2) [:timeline 2 :reasoning] 800)
            [open busy] team (assoc peer tool 768))
    ;; Two late receipts with opposite predicates. Missing counters
    ;; in a legacy receipt must not be interpreted as a full budget.
    (let [network "(plan:when full upper (plan:always 768))"
          branches (str (subs src 0 (str/index-of src "(define choose"))
                     "(define full (network [row b]
                        (and (not (= (data:get row :cap) :none))
                             (= (data:get row :reasoning) (data:get row :cap)))))
                      (define upper (network [row b] (data:get b :output-max)))
                      (define choose " network ")
                      (define plan (generation:after-cut \"tool\" choose peer))")
          eager (str/replace branches network "(network [r b] (select (full r b) (upper r b) 768))")
          partial (assoc-in two [:timeline 2 :reasoning] 800)]
      (sample :branch-true branches two [open one] team high)
      (sample :branch-false branches partial [open one] team (assoc peer tool 768))
      (sample :old-receipt branches (bounds b2) [open (bounds b1)] team (assoc peer tool 768))
      (sample :value-true eager two [open one] team high)
      (sample :value-false eager partial [open one] team (assoc peer tool 768)))
    (finally (iso/shutdown! pool) (shutdown-agents))))
