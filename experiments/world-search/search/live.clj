(ns search.live
  "Trusted facilities for running Lain continuations in an OpenSession."
  (:require [lain-harness.session-mailbox :as mailbox]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.files :as files]
            [propagators.compiler-2.session.host :as host]
            [propagators.experimental.visualization.data :as data]
            [propagators.network :as net]
            [search.adapter :as search]
            [search.flow :as flow]
            [world.primitives :as world]))

(def ^:private combinators
  (delay (files/prepare-extension! {:id ::combinators
                                    :read-files ["propagators/compiler_2/runtime/lain/combinator.lain"]})))

(defn install [s]
  (-> s
      (session/extend-session @combinators)
      (session/extend-session
       (session/session-extension
        {:id ::ports :primitives (into (mailbox/bindings "session")
                                      [['session:export (connected/export-operator)]
                                       ['flow:drain search/drain]])}))
      (world/library "search/session.lain")))

(defn open!
  "Return the standard owner. The caller closes it with host/close!."
  [s]
  (let [owner (host/open! (world/start s) {:auto-advance? false})]
    (try
      (host/step! owner)
      owner
      (catch Throwable error (host/close! owner) (throw error)))))

(defn- port [s run slot]
  (data/payload (data/slot-value (session/network s) (session/binding-value s run) slot)))

(defn- checkpoint [s run]
  (data/payload (net/network-cell-strongest (session/network s) (port s run :state))))

(defn state [owner run]
  (checkpoint (host/current-session owner) run))

(defn submit!
  "Publish one checked receipt and commit the resulting feedback before
   accepting another. The machine is never copied back from an observation."
  [owner run receipt]
  (locking owner
    (let [expected (volatile! nil)]
      (host/publish-input!
       owner (fn [s]
               (let [{:keys [version machine]} (checkpoint s run)]
                 (flow/validate-receipt machine receipt)
                 (vreset! expected (inc version))
                 [(session/publication-input (port s run :ingress)
                                             {:expected version :receipt receipt})])))
      (host/step! owner)
      (let [result (state owner run)]
        (when-not (= @expected (:version result))
          (throw (ex-info "Search feedback did not commit" {:run run})))
        result))))
