(ns observatory.isolate
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io]))

(defn open!
  ([] (open! false))
  ([prepare?] (open! prepare? nil))
  ([prepare? compiler]
   (let [cmd (cond-> ["python3" "-I" (str (System/getenv "OBS_ROOT") "/observatory/sandbox.py")
                       (System/getProperty "java.home") (System/getProperty "java.class.path")]
               prepare? (conj (if (= :history prepare?) "history" "strategies")))
         pb (doto (ProcessBuilder. ^java.util.List cmd)
              (.redirectError java.lang.ProcessBuilder$Redirect/INHERIT))
         env (.environment pb)]
     (.clear env)
     (.put env "PATH" "/usr/bin:/bin")
     (when compiler (.put env "OBS_COMPILER_DIR" compiler))
     (let [p (.start pb)
           reader (io/reader (.getInputStream p))]
       ;; Reserving a worker must never wait for its JVM. The first query
       ;; consumes this signal inside its existing timeout, before writing.
       {:process p :reader reader :writer (io/writer (.getOutputStream p))
        :ready (delay
                 (let [line (.readLine ^java.io.BufferedReader reader)]
                   (when-not (and line (re-matches #"ready [0-9]{1,18}" line))
                     (throw (ex-info "Worker did not start" {:reason :worker-exited})))
                   {:at (System/nanoTime) :prepared (Long/parseLong (subs line 6))}))}))))

(defn close! [{:keys [^Process process restoring]}]
  (when restoring (future-cancel (:job restoring)))
  (when process
    (.destroyForcibly process)
    ;; Reap on interrupted cleanup paths as well as normal shutdown.
    (.join (.onExit process))
    (.close (.getInputStream process))
    (.close (.getOutputStream process))))

(defn query! [{:keys [reader writer ready restoring] :as worker} request]
  (locking worker
    (let [job (future
                ;; A matching demand may arrive during restoration. Wait
                ;; inside its ordinary timeout, never under the pool lock.
                (when restoring @(:job restoring))
                (when ready @ready)
                (.write ^java.io.Writer writer (str (pr-str request) "\n"))
                (.flush ^java.io.Writer writer)
                (if-let [line (.readLine ^java.io.BufferedReader reader)]
                  (edn/read-string line)
                  (throw (ex-info "Isolated worker exited" {:reason :worker-exited}))))
          reply (try (deref job 45000 ::timeout)
                     (catch InterruptedException e
                       (future-cancel job)
                       (throw e))
                     (catch java.util.concurrent.ExecutionException e
                       (throw (ex-info "Worker unavailable" {:reason :worker-exited} e))))]
      (if (= ::timeout reply)
        (do (close! worker) (future-cancel job)
            (throw (ex-info "Worker time limit" {:reason :worker-timeout})))
        reply))))

(defn pool
  "An empty, solve-local cache. Idle capacity never gates concurrent work."
  ([idle uses] (pool idle uses nil))
  ([idle uses compiler]
   (when-not (and (integer? idle) (<= 0 idle 3) (integer? uses) (<= 1 uses 8))
     (throw (ex-info "Invalid isolated worker limits" {})))
   (atom {:capacity idle :limit uses :idle [] :busy #{} :compiler compiler})))

(defn- launch [pool prepare?]
  (if-let [compiler (:compiler @pool)]
    (assoc (open! prepare? compiler) :precompiled true)
    (if prepare? (open! prepare?) (open!))))

(defn- restore-early [worker checkpoint]
  ;; A pure prefix of the first evaluation. No new board is available.
  ;; Retain no result beyond timing and the exact input needed for a hit.
  (let [job (future
              (try
                (let [reply (query! worker (assoc checkpoint :restore-only true))]
                  (when (nat-int? (:restored-ns reply))
                    {:at (System/nanoTime) :duration (:restored-ns reply)}))
                (catch Exception _ nil)))]
    (assoc worker :restoring {:input checkpoint :job job})))

(defn reserve!
  "Reserve one idle process. The optional third argument prepares an
   accepted continuation, never an offer for a future observation."
  ([pool] (reserve! pool false))
  ([pool prepare?]
   (reserve! pool prepare? nil))
  ([pool prepare? checkpoint]
   (when (and checkpoint (not (and (= #{:plan :origin :prior} (set (keys checkpoint)))
                                   (vector? (:origin checkpoint)) (seq (:origin checkpoint)))))
     (throw (ex-info "Expected accepted history" {})))
   (locking pool
     (let [{:keys [capacity idle busy]} @pool]
       (if (and capacity (pos? capacity) (empty? idle) (empty? busy))
         (try
           (let [worker (launch pool prepare?)
                 worker (if checkpoint
                          (try (restore-early worker checkpoint)
                               (catch Throwable t (close! worker) (throw t)))
                          worker)]
             (swap! pool assoc :idle [[worker 0]])
             true)
           (catch java.io.IOException _ false))
         false)))))

(defn- acquire! [pool request]
  (locking pool
    (when (or (nil? @pool) (.isInterrupted (Thread/currentThread)))
      (throw (InterruptedException. "Closed worker pool")))
    (let [idle (:idle @pool)
          [cached uses] (peek idle)
          {:keys [input job]} (:restoring cached)
          expired? (or (and (:process cached) (not (.isAlive ^Process (:process cached))))
                       (and job (or (not (map? request)) (:revision request)
                                    (not= input (select-keys request [:plan :origin :prior]))
                                    (and (realized? job) (nil? @job)))))
          _ (when expired? (close! cached) (swap! pool update :idle pop))
          [worker n] (if (and cached (not expired?)) [cached uses] [(launch pool false) 0])]
      (swap! pool assoc :idle (if (seq idle) (pop idle) idle)
             :busy (conj (:busy @pool) worker))
      [worker (inc n) (and (zero? n) (identical? cached worker))])))

(defn- release! [pool worker n success?]
  (locking pool
    (let [{:keys [busy idle limit capacity]} @pool]
      ;; Shutdown owns the handles it removed, including outstanding calls.
      (when (contains? busy worker)
        (swap! pool update :busy disj worker)
        (if (and success? (not (.isInterrupted (Thread/currentThread)))
                 (< n limit) (< (count idle) capacity))
          (swap! pool update :idle conj [(if (:restoring worker) (dissoc worker :restoring) worker) n])
          (close! worker))))))

(defn pooled-query! [pool request]
  (let [start (System/nanoTime)
        [worker n reserved?] (acquire! pool request)
        ok (volatile! false)]
    (try
      (let [answer (query! worker request)
            restored (when-let [job (get-in worker [:restoring :job])] @job)]
        (when-not (map? answer)
          (throw (ex-info "Malformed isolated worker reply" {})))
        (vreset! ok true)
        (cond-> {:answer answer :use n}
          (and (:timed? request) (= n 1) (:precompiled worker)) (assoc :precompiled true)
          (and (:timed? request) (:ready worker))
          (assoc :startup-ns (if (= n 1) (max 0 (- (:at @(:ready worker)) start)) 0)
                 :prepared-ns (if (= n 1) (:prepared @(:ready worker)) 0))
          (and (:timed? request) restored)
          (assoc :restore-ns (:duration restored)
                 :restore-wait-ns (max 0 (- (:at restored) (max start (:at @(:ready worker))))))
          reserved? (assoc :reserved true)))
      (finally (release! pool worker n @ok)))))

(defn shutdown! [pool]
  (let [{:keys [idle busy]} (locking pool (first (reset-vals! pool nil)))]
    (doseq [worker (concat busy (map first idle))]
      (close! worker))))
