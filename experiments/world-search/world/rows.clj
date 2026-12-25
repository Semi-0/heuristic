(ns world.rows
  "Pure operations on ordered finite collections shared by isolated and
   supervising sessions. No search state or application vocabulary."
  (:require [propagators.compiler-2.runtime.session.extension :as ext]
            [world.primitives :as world]))

(defn- submap? [a b]
  (every? (fn [[k v]] (and (contains? b k) (= v (get b k)))) a))

(def ops
  {'data:take #(vec (take %2 %1))
   'data:count count
   'data:concat #(into (vec %1) %2)
   'data:exclude (fn [xs keys] (filterv (complement (set keys)) xs))
   'data:sort-by #(vec (sort-by %2 %1))
   'data:column (fn [xs k] (mapv k xs))
   'data:zipmap zipmap
   'data:put assoc
   'data:distinct #(vec (distinct %))
   'data:index (fn [xs k] (into {} (map (juxt k identity)) xs))
   'data:values (fn [m ks] (mapv m ks))
   'data:matches? submap?
   'data:submaps (fn [xs row] (filterv #(submap? % row) xs))
   'data:supersets (fn [xs row] (filterv #(submap? row %) xs))})

(def extension
  (ext/extension-bundle
   {:id ::rows :effects []
    :bindings (mapv (fn [[sym f]] [sym (world/data-operator f)]) ops)}))
