(ns observatory.allocation-pool
  "Process-local physical capacity for one provider. Role names and lease
   versions are solve-local. Only provider UUIDs outlive a closed solve.")

(defrecord ProviderPool [limit requests external])

(defn open [limit]
  (when-not (and (integer? limit) (<= 1 limit 128))
    (throw (ex-info "Invalid provider limit" {})))
  (->ProviderPool limit (atom {}) (atom {:outside 0 :unresolved 0})))

(defn observe-external!
  "Refresh the aggregate from other processes. Never accept their payloads
   or place their IDs in a local owner's table of releasable requests."
  [pool {:keys [limit outside unresolved] :as supply}]
  (locking pool
    (when-not (and (= #{:limit :outside :unresolved} (set (keys supply)))
                   (every? integer? [limit outside unresolved])
                   (= limit (:limit pool)) (<= 0 unresolved outside limit)
                   (<= (+ outside (count @(:requests pool))) limit))
      (throw (ex-info "Invalid external provider observation" {})))
    (reset! (:external pool) (dissoc supply :limit))
    (.notifyAll ^Object pool)))

(defn session [pool]
  (when-not (instance? ProviderPool pool)
    (throw (ex-info "Expected a provider pool" {})))
  {:pool pool :owner (Object.)})

(defn unresolved
  "Private IDs handed back by closed solves. Keep these out of the replay."
  [{:keys [requests]}]
  (into #{} (keep (fn [[id entry]] (when (= :unresolved entry) id))) @requests))

(defn snapshot
  "Only external commitments reduce this solve's ceiling. Its own calls
   are already present in the Lain ledger, including lost requests."
  [{:keys [owner pool]}]
  (locking pool
    (let [others (remove #(identical? owner (:owner %)) (vals @(:requests pool)))
          {:keys [outside unresolved]} @(:external pool)]
      {:limit (:limit pool) :outside (+ outside (count others))
       :unresolved (+ unresolved (count (filter #{:unresolved} others)))})))

(defn- publish! [pool next]
  (when (> (+ (:outside @(:external pool)) (count next)) (:limit pool))
    (throw (ex-info "Provider limit exceeded" {})))
  (reset! (:requests pool) next)
  (.notifyAll ^Object pool))

(defn reserve!
  "Commit a whole Lain grant against the sampled supply. A competing
   reservation makes the sample stale before any turn or effect is spent."
  [{:keys [pool owner] :as session} expected ids]
  (locking pool
    (when (= expected (snapshot session))
      (let [requests @(:requests pool)
            grants (into {} (for [[request id] ids] [(str id) {:owner owner :request request}]))]
        (when (or (not= (count grants) (count ids)) (some requests (keys grants)))
          (throw (ex-info "Repeated provider identifier" {})))
        (when (seq grants) (publish! pool (merge requests grants)))
        true))))

(defn owned-id
  "Resolve a solve-local lease for the trusted owner only. Never publish this ID."
  [{:keys [pool owner]} request]
  (locking pool
    (or (some (fn [[id item]]
                (when (and (identical? owner (:owner item)) (= request (:request item))) id))
              @(:requests pool))
        (throw (ex-info "Missing provider reservation" {})))))

(defn release!
  "The live owner has joined its transport and observed terminal evidence."
  [{:keys [pool] :as session} request]
  (locking pool
    (publish! pool (dissoc @(:requests pool) (owned-id session request)))))

(defn detach!
  "After every thread has exited, retain exactly those requests for
   which the owner has no terminal provider evidence."
  [{:keys [pool owner]} unknown]
  (locking pool
    (let [requests @(:requests pool)
          owned (into #{} (keep (fn [[id entry]] (when (identical? owner (:owner entry)) id))) requests)]
      (when-not (every? owned unknown)
        (throw (ex-info "Unknown provider request during close" {})))
      ;; A terminal notification can arrive between client exit and
      ;; shutdown. The owner has joined every thread at this point.
      (let [pending (filterv #(not (:released (get requests %))) unknown)]
        (publish! pool (merge (apply dissoc requests owned) (zipmap pending (repeat :unresolved))))
        pending))))

(defn confirm!
  "Only independent terminal evidence for a detached request can free
   capacity here. Live owners reconcile through runtime/confirm!."
  [pool {:keys [request-id state]}]
  (locking pool
    (let [requests @(:requests pool)]
      (if (and (= "released" state) (= :unresolved (get requests request-id)))
        (do (publish! pool (dissoc requests request-id)) {:status "released"})
        {:status "stale"}))))

(defn report!
  "Accept a trusted provider notification on any thread. During a solve
   the owner must still join the client and reconcile its exact lease.
   The same notification can arrive before loss, during close or later."
  [pool {:keys [request-id state] :as receipt}]
  (locking pool
    (let [requests @(:requests pool)
          entry (get requests request-id)]
      (cond
        (not= state "released") {:status "stale"}
        (= :unresolved entry) (confirm! pool receipt)
        (or (nil? entry) (:released entry)) {:status "stale"}
        :else (do (publish! pool (assoc-in requests [request-id :released] true))
                  {:status "queued"})))))

(defn reported
  "Return only a live owner's reported, disconnected request."
  [{:keys [pool owner]} held]
  (let [requests @(:requests pool)]
    (some (fn [[id request]]
            (let [entry (get requests id)]
              (when (and (:released entry) (identical? owner (:owner entry))
                         (= request (:request entry))) id)))
          held)))

(defn signal! [{:keys [pool]}]
  (locking pool (.notifyAll ^Object pool)))

(defn wait!
  "Wait for local completion, changed supply or a deadline. Notifications
   carry no policy or private request data across owners."
  [{:keys [pool] :as session} supply ready? timeout-ns]
  (let [deadline (+ (System/nanoTime) timeout-ns)]
    (locking pool
      (loop []
        (let [left (- deadline (System/nanoTime))]
          (cond (ready?) :ready
                (and supply (not= supply (snapshot session))) :changed
                (not (pos? left)) :timeout
                :else (do (.wait ^Object pool (long (quot left 1000000)) (int (mod left 1000000)))
                          (recur))))))))
