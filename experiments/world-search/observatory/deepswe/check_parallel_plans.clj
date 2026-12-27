;; Controlled order of receipts, real independent patch checks. The fixed
;; verifier never receives the plan. Only the isolated author evaluates it.
(require '[clojure.data.json :as json] '[clojure.java.io :as io]
         '[clojure.string :as str] '[observatory.allocation :as a]
         '[observatory.allocation-runtime :as rt] '[observatory.isolate :as iso]
         '[search.adapter :as search])
(import '[java.util.concurrent CountDownLatch TimeUnit])

(defn decode [s] (json/read-str s :key-fn keyword))
(defn save! [out row]
  (spit out (str (json/write-str row) "\n") :append true)
  (println (dissoc row :source :sample :reply))
  (flush)
  row)

(defn combine [x y]
  (str "(plan:parallel " x " " y ")"))
(defn scoped [code] (str "(let-cell [plan]\n" code "\nplan)"))
(defn named [expr] (str "(define plan " expr ")"))

(def verifier
  (str "import json,sys,time\nfrom plan_transfer import patch\n"
       "start=time.monotonic_ns()\n"
       "result=patch(int(sys.argv[1])-1,sys.argv[2])\n"
       "print(json.dumps(dict(result,start=start,finish=time.monotonic_ns())))"))
(defn verify! [py dir target role]
  (assert (and (#{4 5} target) (#{"late" "tool"} role)))
  (let [p (doto (ProcessBuilder. ^java.util.List [py "-B" "-c" verifier (str target) role])
            (.directory (io/file dir)) (.redirectErrorStream true))
        _ (.put (.environment p) "PYTHONPATH" ".:..")
        proc (.start p)]
    (try
      (when-not (.waitFor proc 30 TimeUnit/SECONDS)
        (throw (ex-info "Local verifier timeout" {:role role})))
      (let [out (slurp (.getInputStream proc))]
        (assert (zero? (.exitValue proc)) out)
        (decode out))
      (finally (when (.isAlive proc) (.destroyForcibly proc))))))

(defn check-pair! [{:keys [policy pool library out py dir]} target board expr]
  (let [t (get-in board [:clock :elapsed-ms])
        roles (get-in board [:roster :authors])
        candidates (get-in board [:roster :ready])
        start (CountDownLatch. 2)
        release (CountDownLatch. 1)
        source (named expr)
        _ (save! out {:target target :source source})
        invoke (fn [{:keys [role]}]
                 (.countDown start)
                 (assert (.await start 15 TimeUnit/SECONDS))
                 (let [result (verify! py dir target role)]
                   ;; Exercise the failure-first interleaving regardless of OS order.
                   (when (:passed result) (assert (.await release 240 TimeUnit/SECONDS)))
                   result))
        runtime (rt/open! policy {:roles (conj roles "architect") :capacity (:capacity board)
                                  :remaining (:remaining board)} invoke nil)
        history (atom (:timeline board))
        memory (atom nil)
        sample! (fn [phase ms]
                  (let [snapshot (rt/observe! runtime candidates [])
                        busy (mapv :role (:busy snapshot))
                        roster (assoc (:roster board) :ready (:ready snapshot)
                                      :running busy :consultants [])
                        facts (cond-> (assoc board :turn (inc (:version snapshot))
                                             :roster roster :registers 1 :timeline @history
                                             :calls-free (:remaining snapshot)
                                             :clock (assoc (:clock board) :elapsed-ms ms
                                                           :remaining-ms (- 7200000 ms)))
                                @memory (assoc :measurements @memory
                                               :refutations (inc (:refutations board))))
                        sample (rt/sample runtime (when-not @memory [library source]) facts)
                        answer (a/propose! policy pool sample)
                        _ (when (:error answer)
                            (save! out {:target target :phase phase :sample (:observations sample)
                                        :reply answer})
                            (throw (ex-info "No proposal" answer)))
                        decision (rt/submit! runtime sample answer)
                        row (save! out {:target target :phase phase :sample (:observations sample)
                                        :reply answer :held (into {} (map (juxt :role :request)
                                                                         (get-in decision [:board :busy])))
                                        :status (:status decision) :issued (mapv :role (:issued decision))
                                        :cancel (:cancel decision) :remaining (get-in decision [:board :remaining])
                                        :due (zipmap roles (get-in answer [:brief :save-due-ms]))})]
                    (assert (and (= "scheduled" (:status row)) (empty? (:cancel decision))
                                 (:continuation answer)))
                    (reset! memory (into {} (filter #(str/starts-with? (name (key %)) "save-")
                                                     (:brief answer))))
                    row))
        receive! (fn []
                   (let [row (rt/receive! runtime 50000)]
                     (save! out (assoc (select-keys row [:status :request :value :error]) :target target))
                     (assert (and (= "accepted" (:status row)) (map? (:value row))))
                     (:value row)))]
    (try
      (let [opening (sample! "open" t)
            _ (assert (= ["tool" "late"] (:issued opening)))
            failure (receive!)
            _ (assert (false? (:passed failure)))
            _ (swap! history conj {:source (:role failure) :kind "refutation" :id 3 :ms (inc t)})
            reject (sample! "reject" (inc t))
            _ (reset! history (mapv #(hash-map :source "session" :kind "timer"
                                             :id % :ms (+ t %)) (range 4 12)))
            rolled (sample! "rolled" (+ 11 t))
            _ (.countDown release)
            winner (receive!)
            role (:role winner)
            id (get-in opening [:held role])]
        (assert (and (:passed winner) (not= role (:role failure)) id
                     (not (get-in reject [:reply :resample])) (get-in rolled [:reply :resample])))
        (doseq [row [reject rolled]]
          (assert (and (= {role id} (:held row)) (empty? (:issued row))
                       (= [role] (get-in row [:reply :plan :team]))
                       (= (+ 900000 t) (get-in row [:due role]) (get-in opening [:due role]))
                       (= (:remaining row) (- (:remaining board) 2)))))
        (assert (every? empty? ((juxt :busy :draining :unconfirmed) @(:board runtime))))
        (save! out {:target target :winner role :held id
                    :overlap-ns (max 0 (- (min (:finish winner) (:finish failure))
                                         (max (:start winner) (:start failure))))}))
      (finally (.countDown release)
               (save! out (assoc (rt/close! runtime) :target target))))))

(defn check! [config input out py dir]
  (let [cases (into {} (map (juxt :donor identity) (decode (slurp input))))
        {:keys [library offer]} (decode (slurp config))
        plan #(scoped (:direct (cases %)))
        compiler (search/prepare)
        policy (a/with-offer (a/prepare compiler) compiler offer)
        pool (iso/pool 1 8)
        ctx {:pool pool :policy policy :library library :out out :py py :dir dir}
        board (:board (cases 4))
        ask (fn [label code b]
              (let [answer (a/propose! policy pool {:version (:turn b) :observations b
                                                     :source [library (named code)]})]
                (save! out {:control label :source (named code) :sample b :reply answer
                            :credits (get-in answer [:plan :credits]) :error (:error answer)})
                answer))]
    (try
      (doseq [n [4 5]]
        (check-pair! ctx n (:board (cases n)) (combine (plan 2) (plan (dec n)))))
      (doseq [[label code b expected]
              [["duplicate" (combine (plan 2) (plan 5)) board ["tool"]]
               ["one slot" (combine (plan 2) (plan 3)) (assoc board :capacity 1) ["tool"]]
               ["one call" (combine (plan 3) (plan 2)) (assoc board :calls-free 1) ["late"]]
               ["nested" (combine (combine (plan 2) (plan 5)) (plan 3)) board ["tool" "late"]]]]
        (let [answer (ask label code b)
              due (zipmap (get-in answer [:brief :owners]) (get-in answer [:brief :save-due-ms]))]
          (assert (= expected (get-in answer [:plan :credits]) (get-in answer [:plan :team])))
          (assert (= (set expected) (set (for [[role d] due :when (pos? d)] role))))))
      ;; Only the first child advances here. Return a fresh observation with
      ;; the refutation no longer visible. The second child's callback must
      ;; still offer Late, and the first must still remember Tool's failure.
      (let [code (named (combine (plan 2) "(plan:team (data:vector \"late\"))"))
            b (assoc-in board [:roster :consultants] [])
            t (get-in b [:clock :elapsed-ms])
            reject (-> b (update :timeline conj {:id 3 :source "tool" :kind "refutation" :ms (inc t)})
                       (update :turn inc) (update :refutations inc) (update-in [:clock :elapsed-ms] inc))
            rolled (-> reject (update :turn inc) (update-in [:clock :elapsed-ms] inc)
                       (assoc :timeline [{:source "session" :kind "timer" :id 4 :ms (+ t 2)}]))]
        (doseq [[label origin now] [["mixed" [b] reject] ["mixed rolled" [b reject] rolled]]]
          (let [reply (a/propose! policy pool {:source [library code] :origin origin
                                               :observations now :version (:turn now)})]
            (save! out {:control label :source code :origin origin :sample now :reply reply
                        :credits (get-in reply [:plan :credits])})
            (assert (= ["late"] (get-in reply [:plan :credits])) (:error reply))
            (assert (= (= label "mixed rolled") (boolean (:resample reply)))))))
      (let [rich (str "(plan:map-offers (network [rows board offer] "
                      "(data:put offer :alarm true)) " (plan 3) ")")]
        (assert (:error (ask "reject inner alarm" (combine (plan 2) rich) board))))
      (finally (iso/shutdown! pool)))))

(try (apply check! *command-line-args*) (finally (shutdown-agents)))
