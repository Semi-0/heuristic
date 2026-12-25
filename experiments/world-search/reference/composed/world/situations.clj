(ns world.situations
  "History and replay checks. No scheduler or search policy."
  (:require [propagators.cells.cell :as cell]
            [propagators.cells.value :as value]
            [propagators.network :as net]
            [world.primitives :as world]))

(defn ancestry [s]
  (take-while #(not= :none %) (iterate :parent s)))

(defn id [s] (:id (world/lineage (:world s))))
(defn root-id [s] (id (last (ancestry s))))

(defn assignments [s]
  (into {} (for [{:keys [action world]} (ancestry s) :when (= :tell (:op action))]
             [(world/cell-id world (:cell action)) (:value action)])))

(defn current? [s observation]
  (and (#{:ready :contradiction} (:status observation))
       (= observation (world/observe (:world s) (:cell observation)))))

(defn failure? [s observation]
  (and (or (= :contradiction (:status observation))
           (false? (:value observation)))
       (current? s observation)))

(defn- suffix [origin tip]
  (let [[path ancestors] (split-with #(not= (id %) (id origin)) (ancestry tip))]
    (when (seq ancestors) (reverse path))))

(defn- replay-one [s {:keys [world action]}]
  ;; Shadowing creates fresh identities. It cannot be replayed as a shared port.
  (case (:op action)
    :spawn (world/child s action)
    :tell (let [cell (world/cell-id world (:cell action))
                a (world/tell cell (:value action))
                prior (world/observe (:world s) cell)]
            (cond (:open? prior) (world/child s a)
                  (= (:value action) (get (assignments s) cell)) s
                  :else (reduced nil)))
    (reduced nil)))

(defn- consistent? [origin joined]
  ;; Independent actions can collide downstream even with disjoint ports.
  ;; Shared cells are immutable, so only changed cells need observation.
  (let [before (net/net-env (world/network (:world origin)))
        after (world/network (:world joined))]
    (not-any? (fn [[id entry]]
                (and (not (identical? (get before id) entry))
                     (cell/cell? entry)
                     (value/contradiction? (world/base (net/network-cell-strongest after id)))))
              (net/net-env after))))

(defn join
  "Return a joined situation or :incompatible. Neither input is modified."
  [origin left right observations]
  (let [l (suffix origin left) r (suffix origin right)]
    (or (when (and l r)
          (let [path (concat l r)
                joined (reduce replay-one origin path)]
            (when (and joined (consistent? origin joined)
                       (every? #(current? joined %) observations)
                       (every? (fn [{:keys [world action]}]
                                 (or (= :spawn (:op action))
                                     (let [o (world/observe world (:cell action))]
                                       (and (= (:value action) (:value o))
                                            (current? joined o))))) path))
              joined)))
        :incompatible)))
