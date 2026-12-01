(ns lain-harness.editor-cell-results
  (:require [lain-harness.conversation-journal :as journal]
            [lain-harness.editor-compaction :as compaction]
            [lain-harness.editor-dependency-worker :as database]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.host :as host]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.network :as net]))

(defn- payload [x]
  (let [v (connected/payload x)]
    (if (and (map? v) (contains? v :document-page))
      (let [p (:document-page v)]
        (cond (:public-web p) (:public-web p)
              (:web-search p) (:web-search p)
              :else p))
      v)))

(defn- current-origin [events]
  (let [users (map :id (filter journal/request-event? events))
        served (set (map :origin (filter #(= :execution (:kind %)) events)))]
    (or (first (remove served users)) (last users))))

(defn- journal-page [events op id offset]
  (let [events (connected/payload events)
        origin (current-origin events)
        id (connected/payload id)
        id (if (integer? id) (:id (some #(when (= id (:seq %)) %) events)) id)]
    {:document-page (#'compaction/journal-page events origin
                     {:op (connected/payload op) :id id :offset (connected/payload offset)})}))

(def archive-effect
  (reify ops/EffectInterpreter
    (interpret-effect! [_ owner context [op args] emit!]
      (let [snapshot (host/current-session owner)
            network (session/network snapshot)
            events (connected/payload (net/network-cell-strongest network (session/binding-cell snapshot 'chronology)))
            visible (compaction/visible-events events (current-origin events))
            job (future
                  (try
                    (let [result (database/archive! (#'database/directory (str (:run-id context)))
                                   {:events visible :request (str "result-cell/" (:id context)) :selected []
                                    :operation {:context-operation op :args args}} (:cancelled? context))]
                      (when-not ((:cancelled? context)) (emit! {:document-page (:context-result result)})))
                    (catch InterruptedException _)
                    (catch Exception e
                      (when-not ((:cancelled? context)) (emit! {:document-page {:status :error :message (ex-message e)}})))
                    (finally ((:complete! context)))))]
        (fn [] (future-cancel job) {:status :closed})))))

(defn primitive-bindings []
  (when-let [classifier (ns-resolve 'lain-harness.editor-turns 'workspace-tools)]
    (alter-var-root classifier assoc 'result:context-query :archive-query 'result:context-index :archive-index))
  (into [['result:value (connected/primitive 'result:value payload)]
         ['result:get (connected/primitive 'result:get
                        (fn [value & path] (get-in (payload value) (map connected/payload path))))]
         ['result:journal-page (connected/primitive 'result:journal-page journal-page)]]
        (for [[name op] [['result:context-query :query] ['result:context-index :index]]]
          [name (ops/async-op archive-effect
                  (fn [make] (make (fn [& args] (ops/effect-output [op (mapv connected/payload args)])))))])))
