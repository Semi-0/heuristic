(ns lain-harness.editor-dispatch-world
  (:require [clojure.edn :as edn]
            [clojure.string :as str]
            [lain-harness.connected-data :as data]
            [lain-harness.editor-dependency-worker :as deps]
            [lain-harness.subworld-editor :as world]
            [propagators.compiler-2.cps-core :as compiler]
            [propagators.compiler-2.language.ast :as ast]
            [propagators.compiler-2.model.closure-value :as closure]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.network-builder :as nb])
  (:import [java.time Instant Duration]))

(def params '[feedback timed-check])
(def root (list 'network params "direct"))
(defn valid? [x d]
  (and (< d 12) (or (#{"direct" "archive"} x) (some #{x} params)
                    (and (list? x) (= 4 (count x)) (= 'if (first x))
                         (every? #(valid? % (inc d)) (rest x))))))

(defn state []
  (let [p (compiler/compile-program [(list 'define 'heuristic root) 'heuristic])]
    {:network (atom (nb/run-propagators (:net p) (:props p))) :serial (atom 0)
     :frames (atom {"w0" (:env p)}) :masked (atom #{}) :active (atom "w0")
     :dispatches (atom {}) :parents (atom {})}))

(defn action [s op w form]
  (world/frame s w)
  (case op
     :run (let [[feedback timed-check] form]
           (when-not (every? boolean? [feedback timed-check])
             (throw (ex-info "world:run expects a world ID and two booleans" {})))
           (world/inspect! s w)
           {:world w :route (first (world/evaluate! s w (list 'heuristic feedback timed-check)))})
    :inspect (world/inspect! s w)
    :neighbors {:parent (@(:parents s) w) :children (for [[id parent] @(:parents s) :when (= parent w)] id)
                :feeds "conversation-request -> describe-environment -> model:input"}
    (:rewrite :spawn :forget)
    (do (when (= op :rewrite)
          (when-not (and (= (take 2 form) ['network params]) (= 3 (count form)) (valid? (last form) 0))
            (throw (ex-info "Expected network [feedback timed-check] returning direct or archive" {}))))
        (let [child (world/fork! s w (not= op :spawn))]
          (swap! (:parents s) assoc child w)
          (when (= op :rewrite)
            (world/evaluate! s child (list 'define 'heuristic form))
            (swap! (:masked s) disj child)
            (assert (= form (world/inspect! s child)))
            (doseq [a [true false] b [true false]]
              (assert (#{"direct" "archive"} (first (world/evaluate! s child (list 'heuristic a b)))))))
          {:child child :parent w :source (when-not (@(:masked s) child) (world/inspect! s child))}))
    :use (do (world/inspect! s w) (reset! (:active s) w) {:active w})))

(defn surface [x]
  (case (ast/type x)
    :let (list 'let (vec (mapcat (fn [[k v]] [k (when v (surface v))]) (ast/bindings x))) (surface (ast/body x)))
    :let-cell (list 'let-cell (ast/names x) (surface (ast/body x)))
    :sequence (cons 'begin (map surface (ast/body x)))
    :apply (apply list (surface (ast/operator x)) (map surface (ast/args x)))
    :literal (ast/value x)
    :symbol (ast/name x)
    (world/surface x)))

(defn live-source [v]
  (let [c (app/callable-declaration (connected/payload v))]
    (list 'network (closure/closure-inputs c) (surface (closure/closure-body c)))))

(defn recent-times [s events]
  (vec (take-last 6
         (for [e events :when (= :assistant (:kind e))
               :let [r (get @(:dispatches s) (:message-id e))] :when r]
           (let [end (:observed-at e)]
             (assoc (select-keys r [:world :route :start :timed-check :request])
                    :end end :elapsed-ms (.toMillis (Duration/between (Instant/parse (:start r)) (Instant/parse end)))))))))

(defn route [s candidate events]
  (if-not (pos? (or (:version candidate) 0)) candidate
    (let [id (get-in candidate [:packet :id])]
      (locking s
        (if-let [prior (get @(:dispatches s) id)] (:candidate prior)
          (let [origin (first (str/split id #"/update/" 2))
                q (some #(when (= origin (str (:id %))) %) events)
                update? (str/includes? id "/update/")
                page (when update? (last (filter #(= (:id q) (:origin %)) events)))
                page-data (when (= :document-page (:kind page)) (edn/read-string (:text page)))
                command (:dispatch-world page-data)
                result (when command
                         (try (if (= :timings (:op command)) (recent-times s events)
                                (action s (:op command) (:world command) (:form command)))
                              (catch Exception e {:error (ex-message e)})))
                w @(:active s) timed? (str/starts-with? (:text q) "Timed check")
                mode (first (world/evaluate! s w (list 'heuristic update? timed?)))
                mode (if (:context-operation page-data) "archive" mode)
                started (str (Instant/now))
                stamp {:request id :world w :route mode :timed-check timed? :start started}
                note (str "\nRuntime dispatch receipt " (pr-str stamp) "\nRecent completed calls "
                          (pr-str (recent-times s events)) (when command (str "\nWorld API result " (pr-str result))))
                candidate (update-in candidate [:packet :messages 0 :content] str note)
                out (if (= mode "archive") (deps/prepare candidate events) candidate)]
            (swap! (:dispatches s) assoc id (assoc stamp :candidate out :world-result result))
            out))))))

(defn primitive-bindings []
  (let [states (java.util.WeakHashMap.)
        get-state (fn [run] (locking states
                              (or (.get states run) (let [s (state)] (.put states run s) s))))
        page (fn [op w form] {:document-page {:dispatch-world {:op op :world w :form form}}})]
    (into
      [['world:route (connected/primitive 'world:route
                       (fn [candidate events]
                         (let [c (data/unpack candidate) es (data/unpack events)]
                           (if (pos? (or (:version c) 0)) (route (get-state (:run (first es))) c es) c))))]
       ['world:closure (connected/primitive 'world:closure (fn [v] {:document-page {:live-closure (pr-str (live-source v))}}))]
       ['world:run (connected/primitive 'world:run
                     (fn [w feedback timed] (page :run (data/unpack w) (mapv data/unpack [feedback timed]))))]
       ['world:rewrite (connected/primitive 'world:rewrite
                         (fn [w f] (page :rewrite (data/unpack w) (world/definition (data/unpack f)))))]
       ['world:timings (connected/primitive 'world:timings (fn [] (page :timings nil nil)))]]
      (for [op [:inspect :spawn :forget :neighbors :use]
            :let [sym (symbol (str "world:" (name op)))]]
        [sym (connected/primitive sym (fn [w] (page op (data/unpack w) nil)))]))))
