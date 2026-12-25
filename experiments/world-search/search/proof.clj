(ns search.proof
  "Checks at the boundary between TTMS observations and finite proofs."
  (:require [propagators.datastructures.support :as support]
            [world.primitives :as world]
            [world.situations :as sit]))

(defn checked-support [s o]
  (when-not (sit/failure? s o)
    (throw (ex-info "A current failure observation is required" {})))
  (:evidence o))

(defn- matches? [literals assignment]
  (= literals (select-keys assignment (keys literals))))

(defn match [knowledge s assignment]
  (when (= (:root-id knowledge) (sit/root-id s))
    (some (fn [[literals context]]
            (when (and (matches? literals assignment)
                       (world/current-evidence? (world/network (:world s)) context))
              {:kind :failure :root-id (:root-id knowledge)
               :literals literals :context context}))
          (:entries knowledge))))

(defn applicable [knowledge s assignment]
  (or (match knowledge s assignment) :none))

(defn coverage
  "Check one proof per distinct pivot value under exactly this choice prefix.
   The caller supplies the original declared domain, including the empty domain."
  [{:keys [source values remaining prefix root-id successful?]} failures]
  (let [pivots (mapv #(get-in % [:literals source]) failures)
        contexts (map :context failures)]
    (when-not
     (and source root-id (map? prefix) (not (contains? prefix source))
          (vector? values) (every? world/scalar? values)
          (false? successful?) (= [] remaining)
          (= (count failures) (count values) (count (set values)))
          (= (set values) (set pivots))
          (every? (fn [{:keys [kind literals context] :as proof}]
                    (and (= kind :failure) (= root-id (:root-id proof))
                         (contains? literals source)
                         (matches? (dissoc literals source) prefix)
                         (support/support? context) (not (support/unusable? context))))
                  failures)
          (apply support/compatible? contexts))
      (throw (ex-info "Exhaustion requires one compatible failure per declared value" {})))
    {:literals (into {} (mapcat :literals failures))
     :context (into #{} cat contexts)}))

(defn backjump [s {:keys [literals root-id context kind]}]
  (when-not (and (= kind :failure) (= root-id (sit/root-id s))
                 (matches? literals (sit/assignments s))
                 (world/current-evidence? (world/network (:world s)) context))
    (throw (ex-info "Inapplicable explanation" {})))
  (or (some (fn [{:keys [action parent world]}]
              (when (and (= :tell (:op action))
                         (contains? literals (world/cell-id world (:cell action))))
                parent))
            (sit/ancestry s))
      :none))

(defn entries [knowledge {:keys [root-id kind literals context]}]
  (when-not (and (= :failure kind) root-id (map? literals)
                 (support/support? context) (not (support/unusable? context))
                 (or (= {} knowledge) (= root-id (:root-id knowledge))))
    (throw (ex-info "Invalid explanation or different knowledge root" {})))
  (get knowledge :entries {}))
