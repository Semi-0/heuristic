(ns observatory.tasks
  "Trusted contracts and controls. Expected values stay in the supervisor."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]))

(defn resource [name] (slurp (io/resource (str "observatory/fixtures/" name ".lain"))))

(def expression
  {:title "Arithmetic interpreter"
   :problem "Implement an interpreter for one-digit binary expressions. Inputs are ASCII integers."
   :ports
   {"number" {:contract "(number ascii) decodes ASCII 48..57 to a digit."
              :source "(define number\n  (network [ascii] (- ascii 48)))"
              :cases (mapv #(vector (str "(number " (+ 48 %) ")") %) [0 3 9 2])}
    "operator" {:contract "(operator ascii) maps + (43), - (45), * (42) to 1, 2, 3 respectively."
                :source "(define operator\n  (network [ascii]\n    (if (= ascii 43) 1\n      (if (= ascii 45) 2 3))))"
                :cases [["(operator 43)" 1] ["(operator 42)" 3] ["(operator 45)" 2]]}
    "calculate" {:contract "(calculate a op b) computes a+b for 1, a-b for 2, a*b for 3."
                 :bad "(define calculate\n  (network [a op b]\n    (if (= op 1) (+ a b)\n      (if (= op 2) (- b a) (* a b)))))"
                 :source "(define calculate\n  (network [a op b]\n    (if (= op 1) (+ a b)\n      (if (= op 2) (- a b) (* a b)))))"
                 :cases [["(calculate 3 1 4)" 7] ["(calculate 8 2 3)" 5] ["(calculate 4 3 7)" 28]]}
    "interpret" {:contract "(interpret left symbol right) evaluates three ASCII codes using the other networks. Requires number, operator and calculate."
                 :source "(define interpret\n  (network [left symbol right]\n    (calculate (number left) (operator symbol) (number right))))"
                 :cases [["(interpret 51 43 52)" 7] ["(interpret 55 42 50)" 14]]}}
   :held [["(interpret 57 45 53)" 4] ["(interpret 48 45 57)" -9]
          ["(interpret 56 42 57)" 72] ["(interpret 54 43 55)" 13]]})

(def synthesis
  {:title "Recursive synthesis" :problem "Synthesize factorial on natural numbers."
   :ports {"factorial" {:contract "(factorial n) returns n factorial."
                        :source "(define factorial\n  (network [n]\n    (if (< n 2) 1 (* n (factorial (- n 1))))))"
                        :cases [["(factorial 0)" 1] ["(factorial 4)" 24]]}}
   :held [["(factorial 6)" 720] ["(factorial 3)" 6]]})

(def fleet
  {:title "Bicycles and tricycles"
   :problem "A fleet has seven vehicles and seventeen wheels. Infer both counts."
   :ports {"bikes" {:contract "(bikes n wheels) counts bicycles."
                    :source "(define bikes (network [n wheels] (- (* 3 n) wheels)))"
                    :cases [["(bikes 7 17)" 4]]}
           "trikes" {:contract "(trikes n wheels) counts tricycles."
                     :bad "(define trikes (network [n wheels] (- wheels (+ 1 (* 2 n)))))"
                     :source "(define trikes (network [n wheels] (- wheels (* 2 n))))"
                     :cases [["(trikes 7 17)" 3]]}}
   :held [["(+ (bikes 7 17) (trikes 7 17))" 7]
          ["(+ (* 2 (bikes 7 17)) (* 3 (trikes 7 17)))" 17]]})

(def policy
  {:title "Search policy revision"
   :problem "Revise the fixed left-first policy to choose the smaller remaining domain. Break ties left."
   :ports {"pick" {:contract "(pick left right) returns 0 to try the left domain first, 1 for right."
                   :bad "(define pick (network [left right] 0))"
                   :source "(define pick (network [left right] (if (< right left) 1 0)))"
                   :cases [["(pick 3 2)" 1] ["(pick 2 4)" 0] ["(pick 4 4)" 0]]}}
   :held [["(pick 8 3)" 1] ["(pick 5 7)" 0] ["(pick 1 1)" 0]]})

;; Public interactions may inform repair. The terminal suite never does.
(def assembly
  (-> expression
      (assoc :title "Interpreter integration"
             :relations [{:id "operator-law" :ports ["operator"]
                          :cases [["(+ (operator 43) (operator 45))" 3]]}
                         {:id "decode-and-add" :ports ["number" "calculate"]
                          :cases [["(calculate (number 53) 1 4)" 9]]}])
      (assoc-in [:ports "number" :bad]
                "(define number (network [x] (if (= x 53) 6 (- x 48))))")
      (update-in [:ports "calculate"] dissoc :bad)))

(def counts
  (assoc fleet :title "Two fleet repairs"
         :problem "Given the vehicle and wheel totals, count bicycles and tricycles for any feasible fleet."
         :relations [{:id "bike-count" :ports ["bikes"] :cases [["(bikes 5 12)" 3]]}
                     {:id "trike-count" :ports ["trikes"] :cases [["(trikes 5 12)" 2]]}]
         :held [["(bikes 9 23)" 4] ["(trikes 9 23)" 5]
                ["(+ (* 2 (bikes 8 19)) (* 3 (trikes 8 19)))" 19]]))

(def tally
  (-> counts
      (assoc :title "Two fleet repairs and a dependent tally")
      (update :problem str " Use both counts to reconstruct the wheel total.")
      (assoc-in [:ports "wheels"]
                {:contract "(wheels n w) totals the wheels using bikes and trikes."
                 :source "(define wheels (network [n w] (+ (* 2 (bikes n w)) (* 3 (trikes n w)))))"
                 :cases [["(wheels 7 17)" 17]]})
      (update :held conj ["(wheels 9 23)" 23])))

(def catalog {"expression" expression "synthesis" synthesis "fleet" fleet "policy" policy
              "assembly" assembly "counts" counts "tally" tally})

(defn architect [task]
  (str (:problem task) "\nWrite executable Lain source only. Define accepted as a job or nested (all-goals job1 job2). "
       "A job is (job \"name\" (data:vector \"prerequisite-name\") (data:vector \"port\") \"brief\"). "
       "Use lower case letters and hyphens for job names. Use (data:vector) for no dependencies. "
       "Assign each port exactly once. Use no cycles. Reserve the names architect and accepted. "
       (when (> (count (:ports task)) 1)
         (str "Use a separate job per port. Keep independent jobs parallel and declare all dependencies. "
              "Optional (schedule:by job (schedule:during :repair 0 (schedule:fixed 2))) "
              "prioritizes work when slots are limited. Phases are :open :verify :repair, rank 0 to 3, lowest first. "))
       "To race distinct hypotheses for one output, use (compete \"goal\" jobA jobB). "
       "Give both jobs identical needs and ports but distinct names and approaches. Depend on goal, "
       "never the individual authors. Nested competitions are allowed. Use unique names and at most "
       "12 authors overall. Extra attempts use additional request slots. "
       "Use (define name expression) to name jobs. Helpers and networks are allowed.\n"
       (str/join "\n" (map :contract (vals (:ports task))))))

(defn priority? [ranks]
  (and (map? ranks) (= #{:open :verify :repair} (set (keys ranks)))
       (every? #(and (integer? %) (<= 0 % 3)) (vals ranks))))

(defn- valid-job? [{:keys [id needs owns brief] :as job} ids]
  (and (map? job)
       (= #{:id :needs :owns :brief} (set (keys (dissoc job :priority))))
       (or (not (contains? job :priority)) (priority? (:priority job)))
       (string? id) (re-matches #"[a-z][a-z-]{0,40}" id)
       (not (#{"accepted" "architect"} id))
       (vector? needs) (= (count needs) (count (set needs))) (every? ids needs)
       (vector? owns) (seq owns)
       (string? brief) (<= 1 (count brief) 1400)))

(defn jobs [task plan]
  (let [jobs (vec (flatten (if (vector? plan) plan [plan])))
        ids (set (map :id jobs))
        ports (mapcat :owns jobs)]
    (when-not
     (and (<= 1 (count jobs) 12) (= (count ids) (count jobs))
          (= (set ports) (set (keys (:ports task)))) (= (count ports) (count (set ports)))
          (every? #(valid-job? % ids) jobs))
      (throw (ex-info "Invalid jobs, dependencies or port ownership" {})))
    (loop [left jobs done #{} waves []]
      (if (empty? left) waves
        (let [ready (filterv #(every? done (:needs %)) left)]
          (when (empty? ready) (throw (ex-info "Cyclic job graph" {})))
          (recur (vec (remove (set ready) left)) (into done (map :id ready)) (conj waves ready)))))))

(defn authors [job] (get job :alternatives [job]))

(defn teams
  "Expand author names separately from logical dependencies. The SWE
   protocols and old stage replays still require the plain jobs contract."
  [task plan]
  (let [groups (vec (flatten (if (vector? plan) plan [plan])))
        waves (jobs task (mapv #(dissoc % :alternatives) groups))
        index (into {} (map (juxt :id identity)) groups)
        ids (set (keys index))
        races (filter #(contains? % :alternatives) groups)]
    (doseq [{:keys [alternatives needs owns] :as job} races]
      (when-not (and (vector? alternatives) (<= 2 (count alternatives) 12)
                     (not (contains? job :priority))
                     (every? #(and (valid-job? % ids) (= needs (:needs %)) (= owns (:owns %)))
                             alternatives))
        (throw (ex-info "All competitors must implement the same contract" {}))))
    (when-not (and (<= (count (mapcat authors groups)) 12)
                   (apply distinct? (concat ids (map :id (mapcat authors races)))))
      (throw (ex-info "Expected at most 12 authors with unique names" {})))
    (mapv #(mapv (comp index :id) %) waves)))

(defn scripted [task job repair?]
  (str/join "\n\n"
            (map (fn [port]
                   (let [{:keys [bad source]} (get-in task [:ports port])]
                     (if (and bad (not repair?)) bad source))) (:owns job))))

(defn prompt [task job dependencies last-attempt]
  (str (:problem task) "\n" (:brief job)
       "\nReturn only Lain definitions, e.g. (define double (network [x] (* 2 x))). "
       "Use (if (= x 1) a b). Do not import code. Define only your owned exports and fresh helpers.\n"
       (str/join "\n" (map #(get-in task [:ports % :contract]) (:owns job)))
       "\nAvailable dependency source:\n" (str/join "\n" dependencies)
       (when (seq (:peers last-attempt))
         (str "\nOther implementations involved in the failed public check. "
              "Use these for diagnosis only. Keep your original exports.\n"
              (str/join "\n" (:peers last-attempt))))
       (when-let [producer (:producer last-attempt)]
         (str "\nThe failed public combination used the implementation from " producer
              ". The check implicates the combination. Diagnose the cause before revising it."))
       (when last-attempt (str "\nRepair this failed attempt:\n" (:source last-attempt)
                               "\nDiagnostic: " (:reason last-attempt)))))

(defn competition-context [goal id {:keys [prior unavailable calls-left revisions-left tokens-left ms-left]}]
  (let [others (remove #{id} (map :id (:alternatives goal)))]
    (str "\nYour role " id " competes for " (:id goal) " with " (str/join ", " others)
         ". Only a verified implementation can supply this goal. Keep your approach distinct."
         "\nBefore this request there are " calls-left " requests left, " revisions-left
         " for you, " tokens-left " reported tokens and " ms-left " ms remaining."
         (apply str (for [role others :when (contains? unavailable role)]
                      (str "\n" role " is unavailable. No new evidence arrived from this author.")))
         ;; A joint diagnostic is shared with every alternative. Do not
         ;; attribute that failure to peers who never produced the source.
         (apply str (for [role others :let [failure (prior role)]
                          :when (and failure (not (:producer failure)))]
                      (str "\nFailed check for " role " (untrusted diagnostic)\n"
                           (apply str (take 500 (:reason failure)))))))))

(defn control-plan [task mode]
  (if (= mode :solo)
    (str "(define accepted (job \"solo\" (data:vector) (data:vector "
         (str/join " " (map pr-str (keys (:ports task)))) ") \"Implement all ports.\"))")
    (if (= (set (keys (:ports task))) (set (keys (:ports expression))))
      (resource "architect")
      (let [jobs (for [[port {:keys [contract]}] (:ports task)]
                   (str "(job " (pr-str port) " (data:vector) (data:vector "
                        (pr-str port) ") " (pr-str contract) ")"))]
        (str "(define accepted " (reduce #(str "(all-goals " %1 " " %2 ")") jobs) ")")))))
