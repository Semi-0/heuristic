(ns search.stream
  "One open question per input stream. Only the boundary driver writes to stdout."
  (:require [clojure.string :as str]
            [propagators.datastructures.layered-value :as datum]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.runtime.ids :as ids]
            [propagators.compiler-2.runtime.operators.environment :as effects]
            [propagators.compiler-2.session :as session]
            [search.model :as model]
            [world.program :as program]
            [world.primitives :as world]))

(defn console [library]
  (let [out (effects/effect-operator
             {:effect/symbol 'console:out :effect/arities #{1}
              :effect/outbox-id (ids/boundary-outbox-id)
              :boundary/kind ::print
              :effect/normalize (fn [_ [x]] {:status :ready :payload {:value (world/base x) :evidence (datum/support-of x)}})
              :effect/identity-parts vector})]
    (session/extend-session library
      (session/session-extension {:id ::console :primitives [['console:out out]]}))))

(defn- lines [input]
  ;; Let Lain's own reader handle strings, comments and multiline definitions.
  (letfn [(read-more [xs prefix]
            (lazy-seq
             (if-let [line (first xs)]
               (let [src (str prefix line "\n")
                     forms (try (program/forms src)
                                (catch Exception e
                                  (cond
                                    (= "empty compiler-2 source" (.getMessage e)) []
                                    (str/starts-with? (str (.getMessage e)) "EOF while reading") nil
                                    :else (throw e))))]
                 (if forms
                   (concat forms (read-more (rest xs) ""))
                   (read-more (rest xs) src)))
               (when (seq prefix) (throw (ex-info "Incomplete Lain expression" {}))))))]
    (read-more (line-seq input) "")))

(defn- accept [m form]
  (case (when (seq? form) (first form))
    define (model/offer m form)
    console:out (model/listen m form)
    ddb:close (if (= 2 (count form)) (model/close m (second form))
                  (throw (ex-info "Expected (ddb:close result)" {})))
    (throw (ex-info "Expected a hypothesis, console subscription or ddb:close" {}))))

(defn- render [m session {:keys [value evidence]}]
  (let [w (world/current session)
        names (into {} (for [[name selector] (:selectors m)] [(get-in m [:ports selector]) name]))
        sources (for [{:keys [source timestamp]} evidence
                      :let [label (get names source 'observation)
                            v (:value (world/observe w source))]]
                  [label v timestamp])]
    (cond-> [(if (app/compiler-callable? value) 'network value)]
      (seq sources) (conj (vec (sort-by (comp str first) sources))))))

(defn live-source?
  "Terminal listeners and explicit close belong to the streaming driver.
   Plain finite questions keep their full-domain reporting behavior."
  [source]
  (let [[prefix tail] (split-with (complement model/solve-call) (program/forms source))]
    (or (= 'ddb:open (when (seq? (first prefix)) (ffirst prefix)))
        (some #(and (seq? %) (#{'console:out 'ddb:close} (first %))) (rest tail)))))

(defn run [library input solve]
  (let [[prefix [call & more]] (split-with (complement model/solve-call) (lines input))]
    (when-not call (throw (ex-info "Missing ddb:solve" {})))
    (loop [m (model/watch (console library) (str/join "\n" (map pr-str (concat prefix [call]))))
           forms more previous #{}]
      (let [cur (model/snapshot m)
            result (solve cur)
            turn (model/publish m cur result)
            outputs (for [request (:requests turn) :when (= ::print (:boundary/kind request))]
                      (render m (:session turn) (:boundary/payload request)))
            done? (= :satisfied (:status result))]
        (doseq [lines outputs :when (not (previous lines))] (run! prn lines))
        (when (or (:closed m) (not= :open (:status result)))
          (prn (select-keys result (if (:listener m) [:status] [:status :answers]))))
        (flush)
        (if (or done? (:closed m) (empty? forms))
          result
          (recur (accept m (first forms)) (rest forms) (set outputs)))))))
