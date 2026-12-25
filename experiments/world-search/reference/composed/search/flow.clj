(ns search.flow
  "Immutable FIFO execution. The caller supplies the unary application runner."
  (:require [world.primitives :as world]
            [world.situations :as sit]))

(def ^:dynamic *observe* (fn [_]))

(defn machine [state]
  {:ready [{:state state :frames []}] :waiting {} :joins {}
   :steps 0 :answers [] :failures [] :status :running})

(defn- enqueue [m task] (update m :ready conj task))

(defn- schedule [m task k]
  (enqueue m (assoc-in task [:state :next] k)))

(defn- settle [{:keys [ready waiting answers failures] :as m}]
  ;; A completed fork need only keep its products while another child can run.
  (let [active (into #{} (comp (mapcat :frames) (keep :join))
                     (concat ready (vals waiting)))]
    (assoc m :joins (select-keys (:joins m) active)
           :status (cond (contains? m :done) :done
                         (seq ready) :running
                         (seq waiting) :suspended
                         (and (seq failures) (empty? answers)) :failed
                         :else :completed))))

(defn requests [m]
  (mapv :request (sort-by :step (vals (:waiting m)))))

(defn- suspend [m {:keys [state] :as task}]
  (let [s (:situation state)
        cell (world/cell-id (:world s) (:cell state))
        request {:ticket (random-uuid) :checkpoint (sit/id s) :cell cell}]
    (when-not (:open? (world/observe (:world s) cell))
      (throw (ex-info "Suspension requires an open input" {})))
    (assoc-in m [:waiting (:ticket request)]
              (assoc task :request request :step (:steps m)))))

(defn resume [m {:keys [ticket cell value] :as receipt}]
  (let [{:keys [request state frames]} (get-in m [:waiting ticket])
        s (:situation state)]
    (when-not (and request (= request (dissoc receipt :value))
                   (= (:checkpoint request) (sit/id s))
                   (every? #(sit/current? s %) (:observations state)))
      (throw (ex-info "Unknown, stale or consumed request" {})))
    (let [child (world/child s (world/tell cell value))]
      (-> m (update :waiting dissoc ticket)
          (enqueue {:frames frames
                    :state (assoc (dissoc state :cell) :situation child
                                  :value (world/observe (:world child) cell))})
          settle))))

(defn- fail [m {:keys [frames state] :as task} failure]
  (when-not (sit/failure? (:situation state) failure)
    (throw (ex-info "Recovery requires a current false or contradictory observation" {})))
  (let [handlers (drop-while #(not= :recover (:op %)) (rseq frames))]
    (if-let [handler (first handlers)]
      (schedule m (assoc task :frames (vec (reverse (rest handlers)))
                         :state (assoc state :failure failure)) (:right handler))
      (update m :failures conj failure))))

(defn- fork [m task left right]
  (let [id (:steps m)
        branch (fn [side] (update task :frames conj {:op :both :join id :side side}))]
    (-> m
        (assoc-in [:joins id] {:origin (:state task) :left [] :right []})
        (schedule (branch :left) left)
        (schedule (branch :right) right))))

(declare succeed)

(defn- pair [m {:keys [frames state]} {:keys [join side]}]
  (let [{:keys [origin] :as group} (get-in m [:joins join])
        others (group (if (= side :left) :right :left))]
    (reduce
     (fn [m other]
       (let [[l r] (if (= side :left) [state other] [other state])
             checks (vec (distinct (concat (:observations l) (:observations r))))
             joined (sit/join (:situation origin) (:situation l) (:situation r) checks)]
         (if (= :incompatible joined)
           ;; A replay conflict is not a supported proof for a recovery handler.
           (update m :failures conj {:status :incompatible})
           (succeed m {:frames frames
                       :state (assoc origin :situation joined :observations checks
                                     :value [(:value l) (:value r)])}))))
     (update-in m [:joins join side] conj state) others)))

(defn- succeed [m {:keys [frames state] :as task}]
  (if-let [frame (peek frames)]
    (let [outer (assoc task :frames (pop frames))]
      (case (:op frame)
        :then (schedule m outer (:right frame))
        :recover (recur m outer)
        :both (pair m outer frame)))
    (if (every? #(sit/current? (:situation state) %) (:observations state))
      (update m :answers conj (select-keys state [:situation :value :observations]))
      (update m :failures conj {:status :stale}))))

(defn- check-observation [m {:keys [state] :as task}]
  (let [o (:observation state)
        s (:situation state)]
    (cond (and (true? (:value o)) (sit/current? s o))
          (succeed m (update task :state
                             #(-> % (assoc :value true)
                                  (update :observations (fnil conj []) o))))
          (sit/failure? s o) (fail m task o)
          :else (throw (ex-info "Expected a settled Boolean check" {:status (:status o)})))))

(defn- dispatch [m task result]
  (let [task (assoc task :state (dissoc result :signal))]
    (case (:signal result)
      :ok (succeed m task)
      :check (check-observation m task)
      :failed (fail m task (:failure result))
      :wait (suspend m task)
      :yield (-> m (update :answers conj (:yield result)) (enqueue task))
      nil (if (contains? result :done)
            (do (when (or (seq (:frames task)) (seq (:ready m)) (seq (:waiting m)))
                  (throw (ex-info "Terminal step would abandon pending continuations" {})))
                (assoc m :done (:done result)))
            (enqueue m task)))))

(defn step [m invoke]
  (if (not= :running (:status m))
    m
    (let [_ (*observe* m)
          {:keys [state] :as task} (first (:ready m))
          {:keys [op left right] :as k} (:next state)
          m (-> m (update :ready #(vec (rest %))) (update :steps inc))]
      (settle
       (case op
         (:then :recover) (schedule m (update task :frames conj {:op op :right right}) left)
         :either (-> m (schedule task left) (schedule task right))
         :both (fork m task left right)
         (dispatch m task (invoke k state)))))))

(defn drive [m invoke]
  (loop [m m]
    (if (= :running (:status m))
      (recur (step m invoke))
      (get m :done m))))
