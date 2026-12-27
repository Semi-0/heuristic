(ns observatory.view-trial
  "Transfer anonymous rows to the existing isolated planner. Only an exact
   permutation of their indices can cross back into a trusted projection."
  (:require [clojure.java.io :as io]))

(defn- resource [name] (slurp (io/resource (str "observatory/" name ".lain"))))
(def initial (resource "view_default"))
(def ^:private library (resource "feedback"))
(def ^:private experiment (resource "view_worker"))

(defn- row [subject i {:keys [kind tokens needs] :as entry}]
  (cond-> [i (name kind) (= subject (:subject entry)) tokens (count needs)]
    (:reported entry) (conj true (:exit entry))))

(defn- packet [rows subject]
  ;; A single literal table keeps the source small. A missing trailing
  ;; field stays absent on reconstruction. Rank the entire sample once.
  (str "(define view:result (prioritize (data:records "
       "(data:vector :id :kind :focus :tokens :dependencies :reported :exit) "
       "(data:get " (pr-str {:rows (mapv (partial row subject) (range) rows)}) " :rows))))"))

(defn- program [rows subject incumbent proposal]
  (str "(define view:library " (pr-str library) ")\n"
       "(define view:sample " (pr-str (packet rows subject)) ")\n"
       "(define view:source " (pr-str incumbent) ")\n"
       "(define view:proposal " (pr-str (or proposal "")) ")\n"
       experiment))

(defn- decode [rows chunks]
  ;; Preserve the worker's bounded-vector contract. Check one global
  ;; permutation, including duplicates or omissions across chunk boundaries.
  (when (and (vector? chunks) (every? vector? chunks)
             (= (mapv count (partition-all 128 rows)) (mapv count chunks)))
    (let [order (into [] cat chunks)]
      (when (and (every? nat-int? order) (= (set (range (count rows))) (set order)))
        (mapv (comp :id rows) order)))))

(defn sample! [query rows subject incumbent proposal]
  (let [t (System/nanoTime)
        answer (if (and (<= (count rows) 512)
                        (every? #(and (string? %) (<= 1 (count %) 4096))
                                (cond-> [incumbent] proposal (conj proposal))))
                 (try
                   (let [source (program rows subject incumbent proposal)]
                     (if (> (count source) 32768)
                       {:error :capacity}
                       (let [result (query {:plan source :observations {} :timed? true})
                             a (decode rows (get-in result [:plan :incumbent]))
                             b (when proposal (decode rows (get-in result [:plan :candidate])))]
                         (if (and a (or (nil? proposal) b))
                           {:incumbent a :candidate b}
                           {:error (if (:error result) :evaluation :permutation)}))))
                   (catch InterruptedException e (throw e))
                   (catch Exception _ {:error :worker}))
                 {:error :capacity})]
    (assoc answer :worker-ns (- (System/nanoTime) t))))
