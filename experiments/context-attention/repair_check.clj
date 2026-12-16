;; Score an editor-authored alert against the original wire and a new source.
(require '[clojure.edn :as edn] '[clojure.java.io :as io]
         '[propagators.compiler-2.session :as session] '[propagators.compiler-2.session.host :as host]
         '[propagators.compiler-2.session.connected :as connected]
         '[propagators.datastructures.reducer-cell :as reducer]
         '[lain-harness.binding-struct :as bindings])

(def root (io/file (System/getenv "LAIN_HARNESS_ROOT")))
(doseq [module ["editor_turns" "editor_compaction"]]
  (load-file (str (io/file root "experiments/editor-chat" (str module ".clj")))))

(defn policy [file]
  (let [forms (edn/read-string (str "[" (slurp file) "]"))
        [form] forms
        operators '#{network if switch let let-cell -> + - * / < <= > >= = and or not identity}]
    (when-not (and (= 1 (count forms)) (seq? form) (= 'network (first form))
                   (vector? (second form)) (= 2 (count (second form)))
                   (every? symbol? (second form))
                   (every? #(contains? operators (first %)) (filter seq? (tree-seq coll? seq form))))
      (throw (ex-info "Expected one pure two-input Lain network" {})))
    form))

(defn events [owner]
  (let [cell (session/binding-value (host/current-session owner) 'editor:context-events)]
    (mapv #(select-keys (:value %) [:label :text]) (:records (reducer/reduced-result (connected/payload cell))))))

(defn samples! [owner source inputs]
  (mapv (fn [n]
          (let [before (count (events owner))]
            (host/publish-input! owner
              (fn [s] [(session/publication-input (session/binding-cell s source) n)]))
            (subvec (events owner) before))) inputs))

(defn attach! [owner form source floor output]
  (host/extend-source! owner (pr-str (list '-> (list form source floor) output))))

(defn check-repair! [broken candidate]
  (let [owner (host/open! (session/create-session))]
    (try
      (host/extend! owner (session/session-extension {:id :editor :primitives
              (concat (bindings/primitive-bindings) (lain-harness.editor-compaction/history-bindings))}))
      (let [defs (edn/read-string (str "[" (slurp (io/file root "lib/editor-session.lain")) "]"))]
        (doseq [form defs :when (and (= 'define (first form))
                                     (#{'editor:context-events 'context:input} (second form)))]
          (host/extend-source! owner (pr-str form))))
      (host/extend-source! owner "(define tank (let-cell [p] p)) (define original-out (let-cell [p] p))
          (context:input :west original-out)")
      (attach! owner broken 'tank 10 'original-out)
      (let [initial (samples! owner 'tank [13 6 12 9 14])
            _ (assert (every? empty? initial) "The incident must reproduce before repair")
            _ (attach! owner candidate 'tank 10 'original-out)
            initial-events (events owner)
            west (samples! owner 'tank [12 7 7 10 5 13])
            _ (host/extend-source! owner "(define reserve (let-cell [p] p))
                   (define fresh-out (let-cell [p] p)) (context:input :east fresh-out)")
            prior-transfer (events owner)
            _ (attach! owner candidate 'reserve 21 'fresh-out)
            transfer-events (events owner)
            east (samples! owner 'reserve [25 17 17 21 9 22])
            both (samples! owner 'tank [8])
            event (fn [label n] [{:label label :text (str n)}])
            expected (fn [label a b] [[] (event label a) [] [] (event label b) []])
            checks {:quiet-on-install (and (empty? initial-events) (= prior-transfer transfer-events))
                    :original (= west (expected :west 3 5))
                    :unseen (= east (expected :east 4 12))
                    :original-still-wired (= both [(event :west 2)])}]
        {:before initial :west west :east east :after-transfer both :checks checks
         :passed (every? true? (vals checks))})
      (finally (host/close! owner)))))

(let [[before after] *command-line-args*]
  (prn (check-repair! (policy before) (policy after)))
  (shutdown-agents))
