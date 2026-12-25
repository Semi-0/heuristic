(ns observatory.swe.programs
  "Trusted Lain sources and pure queries shared by headless clients and the bridge."
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io]
            [search.adapter :as search]))

(defn- source [file] (slurp (io/resource (str "observatory/" file ".lain"))))

;; Only this local catalog selects resources. Journal inputs are numeric
;; indices, never filenames or source. Preserve the bytes of prior editions.
;; Arrays of strings are also EDN vectors. Keep the JSON transport library
;; confined to the SWE bridge so ordinary OpenSession clients need only core.
(def controllers (edn/read-string (slurp (io/resource "observatory/swe/controllers.json"))))
(def current-edition (count controllers))

(defn frontier-modules [edition]
  ;; Preserve the separators of the recorded controller source exactly.
  (let [[notice & policy] (nth controllers (dec edition))]
    (into (mapv (fn [name] [name (str (source name) "\n")])
                ["exploration" "coordination" "feedback" "learning" notice "scheduling"])
          (map (fn [name] [name (source name)])) policy)))

(defn controller-text [modules] (apply str (map second modules)))

(defn composed
  ([file] (composed file current-edition))
  ([file edition]
   (if (= file "frontier")
     (controller-text (frontier-modules edition))
     (str (source "exploration") "\n" (source (str "swe/" file))))))

(defn prepare-frontier [lib source]
  (let [template (search/open-flow lib source)]
    {:contract (get-in template [:machine :ready 0 :state :contract])
     :queries (into {} (for [entry [:next :compare :known :judge :react :withdraw :configure]]
                         [entry (delay (search/prepare-query template entry))]))}))

(defn policy [frontier cursor entry fields]
  ;; Supply immutable data to a trusted unary continuation. Always start at
  ;; the original cursor, so a scheduling query can't advance the proof.
  (let [branches (into {} (for [{:keys [state]} (vals (get-in cursor [:machine :waiting]))]
                            [(get-in state [:request :target :id]) state]))
        query @(get-in frontier [:queries entry])]
    (query (assoc fields :branches branches))))
