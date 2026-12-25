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

(defn- reachable-inboxes [{:keys [ready waiting inboxes]}]
  ;; A reducer may itself wait or be parked inside another receiver.
  (loop [tasks (concat ready (vals waiting)) seen #{}]
    (let [ids (into #{} (comp (mapcat :frames) (keep :inbox) (remove seen)) tasks)]
      (if (empty? ids) seen
        (recur (mapcat inboxes ids) (into seen ids))))))

(defn tasks [{:keys [ready waiting inboxes]}]
  (concat ready (vals waiting) (mapcat identity (vals inboxes))))

(defn outstanding [m]
  (into #{} (keep #(get-in % [:request :ticket])) (tasks m)))

(defn- settle [{:keys [ready waiting answers failures inboxes] :as m}]
  ;; A completed fork need only keep its products while another child can run.
  (let [m (if (seq inboxes)
            (update m :inboxes select-keys (reachable-inboxes m)) m)
        active (into #{} (comp (mapcat :frames) (keep :join)) (tasks m))]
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

(defn validate-receipt [m {:keys [ticket] :as receipt}]
  (let [{:keys [request state] :as task} (get-in m [:waiting ticket])
        s (:situation state)]
    (when-not (and request (world/scalar? (:value receipt)) (= request (dissoc receipt :value))
                   (= (:checkpoint request) (sit/id s))
                   (every? #(sit/current? s %) (:observations state)))
      (throw (ex-info "Unknown, stale or consumed request" {})))
    task))

(defn resume [m {:keys [ticket cell value] :as receipt}]
  (let [{:keys [state frames]} (validate-receipt m receipt)
        child (world/child (:situation state) (world/tell cell value))]
    (-> m (update :waiting dissoc ticket)
        (enqueue {:frames frames
                  :state (assoc (dissoc state :cell) :situation child
                                :value (world/observe (:world child) cell))})
        settle)))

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
                       :state (assoc origin :situation joined
                                     :observations (mapv #(sit/joined-observation
                                                           (:situation l) (:situation r) joined %) checks)
                                     :value [(:value l) (:value r)])}))))
     (update-in m [:joins join side] conj state) others)))

(defn- cancel-race [m id]
  (let [sibling? (fn [t] (some #(= id (:race %)) (:frames t)))]
    (-> m (update :ready #(filterv (complement sibling?) %))
        (update :waiting #(into {} (remove (comp sibling? val)) %)))))

(defn- verified? [state]
  (and (seq (:observations state))
       (every? #(sit/current? (:situation state) %) (:observations state))))

;; Receive one child result. The reducer owns the original parent state.
;; Park peer continuations with their exact request and inner frames. They
;; are unavailable for delivery until the reducer explicitly asks again.
(defn- deliver-child [m {:keys [frames state]} {:keys [group arm parent after]}]
  (let [depth (count frames)
        member #(let [frame (get (:frames %) depth)] (when (= group (:group frame)) frame))
        keep-peer (fn [t]
                    (when-let [f (member t)]
                      (when (not= (:name (:arm f)) (:name arm))
                        (assoc t :arm (:arm f) :frames (vec (drop (inc depth) (:frames t)))))))
        peers (into [] (keep keep-peer) (concat (:ready m) (vals (:waiting m))))
        arrival (assoc (select-keys state [:situation :value :observations]) :name (:name arm))]
    (when-not (every? #(sit/current? (:situation state) %) (:observations state))
      (throw (ex-info "Stale child result" {})))
    (-> m
        (update :ready #(filterv (complement member) %))
        (update :waiting #(into {} (remove (comp member val)) %))
        (assoc-in [:inboxes group] peers)
        (schedule {:frames (conj frames {:op :inbox :inbox group})
                   :state (assoc parent :arrival arrival)} after))))

(defn- receive [m {:keys [frames state]} {:keys [arms after]}]
  (let [inbox (:inbox (peek frames))
        prior (when inbox (get-in m [:inboxes inbox]))
        frames (if inbox (pop frames) frames)
        group (:steps m)
        names (mapv :name arms)
        by-name (group-by #(get-in % [:arm :name]) prior)]
    (when-not (and (vector? arms) (seq arms) (every? some? names) (every? :body arms)
                   (= (count names) (count (set names))) (or (nil? inbox) prior))
      (throw (ex-info "Expected distinct named continuations and a live receiver" {})))
    (reduce
     (fn [m {:keys [name body] :as arm}]
       (let [stack (conj frames {:op :receive :group group :arm arm :parent state :after after})
             peers (get by-name name)]
         (if (and (seq peers) (= arm (:arm (first peers))))
           (reduce (fn [m t]
                     (let [t (-> t (dissoc :arm) (update :frames #(into stack %)))]
                       (if-let [ticket (get-in t [:request :ticket])]
                         (assoc-in m [:waiting ticket] t)
                         (enqueue m t)))) m peers)
           (schedule m {:frames stack :state state} body))))
     (if inbox (update m :inboxes dissoc inbox) m) arms)))

(defn- succeed [m {:keys [frames state] :as task}]
  (if-let [frame (peek frames)]
    (let [outer (assoc task :frames (pop frames))]
      (case (:op frame)
        :receive (deliver-child m outer frame)
        :inbox (recur m outer)
        :then (schedule m outer (:right frame))
        :recover (recur m outer)
        :race (if (and (verified? state)
                       (> (count (:observations state)) (:prior frame)))
                (recur (cancel-race m (:race frame)) outer)
                (update m :failures conj {:status :unverified}))
        :repeat (schedule m outer (:repeat frame))
        :budget (recur m outer)
        :restore (recur m (assoc-in outer [:state (:key frame)] (:old frame)))
        :restore-world (recur m (update outer :state merge (:saved frame)))
        :memo (recur (if (and (verified? state) (= (sit/id (:situation state)) (:world frame)))
                       (assoc-in m [:memo (:key frame)] (select-keys state [:value :observations]))
                       m) outer)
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

(defn- scope [m task key value body]
  (schedule m (-> task
                  (update :frames conj {:op :restore :key key :old (get-in task [:state key])})
                  (assoc-in [:state key] value)) body))

(defn- over-budget? [m task]
  (some (fn [{:keys [start calls tokens time limits]}]
          (and limits
               (or (> (- (:steps m) start) (:steps limits Long/MAX_VALUE))
                   (and (= :agent (get-in task [:state :next :op]))
                        (>= (- (:calls m 0) calls) (:calls limits Long/MAX_VALUE)))
                   (>= (- (:tokens m 0) tokens) (:tokens limits Long/MAX_VALUE))
                   (>= (- (System/currentTimeMillis) time) (:ms limits Long/MAX_VALUE)))))
        (:frames task)))

(defn- compound [m {:keys [state] :as task} k]
  (let [{:keys [op left right body target]} k
        s (:situation state)
        push-frame #(update task :frames conj %)
        observation #(world/observe (:world s) (or (:cell %) %))]
    (case op
      :race (let [arm (push-frame {:op :race :race (:steps m) :prior (count (:observations state))})]
              (-> m (schedule arm left) (schedule arm right)))
      :verify (check-observation m (assoc-in task [:state :observation] (observation target)))
      :agent
      (let [owner (or (:agent state) (:owner k))
            port (:port target)
            test (:cell target)]
        (when-not (and port test (some #{(:kind k)} (:capabilities owner)))
          (throw (ex-info "Agent needs a permitted operation and a checked output port" {})))
        (suspend (update m :calls (fnil inc 0))
                 (assoc task :state (assoc state :cell port :request (assoc k :owner owner)
                                           :next {:op :verify :target test}))))
      :repeat
      (let [o (observation (:test k))]
        (if (and (= :ready (:status o)) (true? (:value o)))
          (check-observation m (assoc-in task [:state :observation] o))
          (schedule m (push-frame {:op :repeat :repeat k}) body)))
      :budget (schedule m (push-frame {:op :budget :limits (:limits k) :start (:steps m)
                                       :calls (:calls m 0) :tokens (:tokens m 0)
                                       :time (System/currentTimeMillis)}) body)
      :world (let [saved {:situation s :observations (:observations state)}
                   local {:world (:world k) :parent :none :action :initial}]
               (schedule m (-> (push-frame {:op :restore-world :saved saved})
                               (update :state assoc :situation local :observations [])) body))
      :owner (scope m task :agent (:agent k) body)
      :observer (scope m task :tracer (:tracer k) body)
      :memo
      (let [key [(sit/id s) (:evidence k) body (:observations state) (:value state) (:agent state)]
            hit (get-in m [:memo key])]
        (when-not (every? #(sit/current? s %) (:evidence k))
          (throw (ex-info "Stale memo key" {})))
        (if hit (succeed m (update task :state merge hit))
            (schedule m (push-frame {:op :memo :key key :world (sit/id s)}) body))))))

(defn step [m invoke]
  (if (not= :running (:status m))
    m
    (let [_ (*observe* m)
          {:keys [state] :as task} (first (:ready m))
          {:keys [op left right] :as k} (:next state)
          m (-> m (update :ready #(vec (rest %))) (update :steps inc))]
      (settle
       (cond
         (over-budget? m task) (update m :failures conj {:status :budget})
         (#{:verify :agent :race :repeat :budget :world :owner :observer :memo} op)
         (compound m task k)
         :else
         (case op
         :receive (receive m task k)
         (:then :recover) (schedule m (update task :frames conj {:op op :right right}) left)
         :either (-> m (schedule task left) (schedule task right))
         :both (fork m task left right)
         (dispatch m task (invoke k state))))))))

(defn drive [m invoke]
  (loop [m m]
    (if (= :running (:status m))
      (recur (step m invoke))
      (get m :done m))))
