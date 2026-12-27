(ns observatory.trace
  "Public, ordered run records and declarative trace selection."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [graph.json :as json]))

(def channels
  {:goals #{:plan :checked :join :accepted :admit :promote :joint :recheck :reopen}
   :agents #{:admit :dispatch :reply :unavailable :retire :arrival}
   :worlds #{:checked :join :backjump :promote :joint :recheck :reopen}
   :continuations #{:step :dispatch :resume :admit :promote :retire :joint :recheck :reopen}
   :evidence #{:checked :join :accepted :promote :joint :recheck :reopen}
   :recovery #{:backjump :rejected :stopped :unavailable :reopen}
   :source #{:plan :reply :checked :recheck}})

(defn project [{:keys [kind args]} event]
  (case kind
    :record (project (first args) event)
    :combine (let [matches (keep #(project % event) args)]
               (when (seq matches) (apply merge matches)))
    :filter (when (= (get event (second args)) (nth args 2)) (project (first args) event))
    :project (some-> (project (first args) event) (select-keys (second args)))
    (when (and ((get channels kind #{}) (:type event))
               (or (empty? args) (#{"run" "world" "goal" "accepted"} (first args))
                   (= (:id event) (first args))))
      event)))

(defn encode [value]
  ;; Reject nonportable control bytes at the input boundary as well. Compiler
  ;; diagnostics may include them, so scrub any that reach the writer.
  (str/replace (json/write-json value) #"[\x00-\x1f]" "�"))

(defn feeds [layout]
  (letfn [(visit [{:keys [kind args]}]
            (case kind
              :link (visit (second args))
              :tabs (mapcat visit (first args))
              (:below :beside) (mapcat visit args)
              (:graph :source :inspect :timeline) [[kind (first args)]]
              []))]
    (vec (visit layout))))

(defn journal [sink layout]
  (let [subscriptions (feeds layout)
        start (System/nanoTime)
        events (atom [])
        elapsed #(quot (- (System/nanoTime) start) 1000000)]
    {:events events :elapsed elapsed
     :emit (fn [type fields]
             (let [raw (assoc fields :seq (count @events) :ms (elapsed) :type type)
                   e (assoc raw :views (vec (for [[view tracer] subscriptions :when (project tracer raw)] view)))]
               (swap! events conj e)
               (when sink (sink e))
               e))}))

(defn read-events [path]
  (with-open [r (io/reader path)]
    (mapv (fn [line] (let [e (json/read-json line)]
                       (cond-> (update e :type keyword)
                         (:op e) (update :op keyword)
                         (:phase e) (update :phase keyword))))
          (line-seq r))))

(defn record! [file execute]
  (io/make-parents file)
  (with-open [out (io/writer file)]
    (execute (fn [e] (.write out (str (encode e) "\n")) (.flush out)))))
