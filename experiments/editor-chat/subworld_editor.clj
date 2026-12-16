(ns lain-harness.subworld-editor
  (:require [clojure.edn :as edn]
            [clojure.string :as str]
            [lain-harness.blazux :as model]
            [lain-harness.connected-data :as data]
            [propagators.compiler-2.cps-core :as compiler]
            [propagators.compiler-2.compiler.basis :as basis]
            [propagators.compiler-2.language.ast :as ast]
            [propagators.compiler-2.model.closure-value :as closure]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.runtime.application :as app]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.operators :as ops]
            [propagators.ids :as ids]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.host :as host]
            [propagators.network :as net]
            [propagators.network-builder :as nb]))

(def params '[revising first-run newest oldest])

(defn surface [node]
  (case (ast/type node)
    :literal (ast/value node)
    :symbol (ast/name node)
    :apply (apply list (surface (ast/operator node)) (map surface (ast/args node)))
    :if (list 'if (surface (ast/condition node)) (surface (ast/then-expression node))
              (surface (ast/else-expression node)))
    :if-topology (list* 'if (surface (ast/condition node)) (map surface (ast/args node)))
    (throw (ex-info "Unsupported expression in heuristic" {:kind (ast/type node)}))))

(defn definition [callable]
  (let [c (app/callable-declaration callable)
        body (surface (closure/closure-body c))]
    (when-not (= '-> (first body)) (throw (ex-info "Missing closure return" {})))
    (list 'network (closure/closure-inputs c) (second body))))

(defn validate! [form]
  (letfn [(valid? [x depth]
            (and (< depth 12)
                 (or (string? x) (boolean? x) (some #{x} params)
                     (and (list? x) (= 4 (count x)) (= 'if (first x))
                          (every? #(valid? % (inc depth)) (rest x))))))]
    (when-not (and (seq? form) (= 3 (count form)) (= 'network (first form))
                   (= params (second form)) (valid? (last form) 0))
      (throw (ex-info "Expected (network [revising first-run newest oldest] BODY) with if, parameters and string literals" {})))))

(defn command-bindings []
  (let [one (fn [op] (basis/primitive-operator (fn [w] [op w])))]
    [['world:inspect (one 'world:inspect)] ['world:spawn (one 'world:spawn)]
     ['world:forget (one 'world:forget)] ['world:neighbors (one 'world:neighbors)]
     ['run:inspect (one 'run:inspect)]
     ['world:run (basis/primitive-operator (fn [w task] ['world:run w task]))]
     ['world:rewrite (basis/primitive-operator
                      (fn [w callable] ['world:rewrite w (definition callable)]))]]))

(defn validate-command! [form]
  (let [[op target arg] form]
    (when-not (and (list? form) (string? target)
                   (case op
                     (world:inspect world:spawn world:forget world:neighbors run:inspect) (= 2 (count form))
                     world:run (and (= 3 (count form)) (#{"first" "latest"} arg))
                     world:rewrite (and (= 3 (count form)) (do (validate! arg) true))
                     false))
      (throw (ex-info "Invalid subworld tool call" {})))))

(defn make-session [source]
  (validate! source)
  (let [p (compiler/compile-expr-with-bindings
           (compiler/parse-form (list 'define 'heuristic source))
           (into (basis/default-bindings) (command-bindings)))]
    {:network (atom (nb/run-propagators (:net p) (:props p)))
     :frames (atom {"w0" (:env p)}) :masked (atom #{}) :runs (atom {}) :serial (atom 0)}))

(defn frame [s w] (or (get @(:frames s) w) (throw (ex-info "Unknown world" {:world w}))))
(defn evaluate! [s w form]
  (let [id (frame s w)
        p (compiler/compile-form form id {:net @(:network s) :seed [:world id (swap! (:serial s) inc) form]})
        n (nb/run-propagators (:net p) (:props p))]
    (reset! (:network s) n)
    [(net/network-cell-strongest n (:cell p)) (:cell p)]))
(defn inspect! [s w]
  (when (@(:masked s) w) (throw (ex-info "heuristic is forgotten here" {:world w})))
  (definition (first (evaluate! s w 'heuristic))))

(defn fork! [s w shadow?]
  (let [id (ids/new-node-id)
        p (env/declare-child @(:network s) (frame s w) id
                             (if shadow? [['heuristic (env/cell-binding (ids/new-node-id))]] []))
        name (str "w" (count @(:frames s)))]
    (reset! (:network s) (nb/run-propagators (:net p) (:props p)))
    (swap! (:frames s) assoc name id)
    (when (or shadow? (@(:masked s) w)) (swap! (:masked s) conj name))
    name))

(defn rewrite! [s w source]
  (validate! source)
  (let [before (when-not (@(:masked s) w) (inspect! s w))
        child (fork! s w true)]
    (evaluate! s child (list 'define 'heuristic source))
    (swap! (:masked s) disj child)
    (when-not (and (= source (inspect! s child)) (or (nil? before) (= before (inspect! s w))))
      (throw (ex-info "Closure verification failed" {})))
    child))

(defn run-model! [role question cancelled? limit]
  (when (< (parse-long (second (re-find #"MemAvailable:\s+(\d+)" (str/join "\n" (java.nio.file.Files/readAllLines (java.nio.file.Paths/get "/proc/meminfo" (make-array String 0))))))) (* 10 1024 1024))
    (throw (ex-info "Paused at the 10 GiB host RAM reserve" {})))
  (let [start (System/nanoTime)
        transport (model/completion-transport {:max-tokens limit :enable-thinking false :timeout-ms 60000})
        r (transport {:messages [{:role "system" :content role} {:role "user" :content question}]
                      :cancelled? cancelled?})]
    (assoc (select-keys r [:text :finish-reason :usage])
           :seconds (/ (double (- (System/nanoTime) start)) 1e9))))

(defn run-case! [s w which emit cancelled?]
  (inspect! s w)
  (let [first? (case which "first" true "latest" false)
        tag #(subs (str (random-uuid)) 0 8)
        oldest (str "bracket-check first value=" (tag)) newest (str "bracket-check retry value=" (tag))
        id (str "r" (inc (count @(:runs s))))
        [packet cell] (evaluate! s w (list 'heuristic false first? newest oldest))
        expected (last (str/split (if first? oldest newest) #"value="))
        question (str "What did the " which " run of bracket-check return?\nSelected receipt: " packet)
        _ (emit "Dispatch" (str id " · " w " · " question))
        reply (run-model! "Return only the string after value= in the supplied receipt." question cancelled? 150)
        result (assoc reply :run id :world w :question which :selected packet :expected expected
                      :pass (and (= "stop" (:finish-reason reply)) (= expected (str/trim (:text reply)))))]
    (swap! (:runs s) assoc id {:result result :cell cell :network @(:network s)})
    (emit "Feedback" (pr-str result))
    result))

(defn neighbors [s run]
  (let [{:keys [network cell]} (or (get @(:runs s) run) (throw (ex-info "Unknown run" {})))
        graph (net/net-graph network)]
    {:cell (str (ids/unwrap-node-id cell))
     :upstream (mapv (comp str ids/unwrap-node-id)
                     (distinct (mapcat #(:inputs (get graph %)) (:inputs (get graph cell)))))}))

(def api "Return exactly ONE Lain tool expression per turn. Tools: (world:inspect \"w0\"), (world:spawn \"w0\"), (world:neighbors \"r1\"), (run:inspect \"r1\"), (world:forget \"w0\"), (world:rewrite \"w0\" (network [revising first-run newest oldest] BODY)), (world:run \"w1\" \"first\"), (world:run \"w1\" \"latest\"). Rewrite forks a fresh named child. BODY may use if, booleans, parameters and strings. For revising=true the network returns the instruction that will guide your next decision. Otherwise return one of the provided receipt arguments. first-run is true for first and false for latest. newest and oldest are the actual matching receipts for this run. Inspect the parent first. Repair and test BOTH first and latest in the SAME child. Do not copy result codes. Stop condition is checked automatically.")

(defn experiment! [source emit cancelled?]
  (let [s (make-session source)
        baseline (run-case! s "w0" "first" emit cancelled?)]
    (loop [w "w0" log [baseline] i 0]
      (when (cancelled?) (throw (InterruptedException.)))
      (let [runs (map :result (vals @(:runs s)))
            passed (set (map :question (filter #(and (= w (:world %)) (:pass %)) runs)))]
        (cond
          (and (not= w "w0") (= passed #{"first" "latest"}))
          (emit "Verified" (str w " passed fresh first and latest cases. Root: " (pr-str (inspect! s "w0"))
                                "\nChild: " (pr-str (inspect! s w))))
          (>= i 10) (emit "Stopped" "Ten supervisor calls used. See the last receipt.")
          :else
          (let [instruction (first (evaluate! s w '(heuristic true false "latest" "first")))
                _ (emit "Supervisor" (str w " · revision instruction: " instruction))
                r (run-model! (str "You are Lain. " api) (str instruction "\nResults, in order:\n" (pr-str log)) cancelled? 600)
                text (str/trim (:text r))
                _ (emit "Lain" text)
                [active result]
                (try
                  (when-not (= "stop" (:finish-reason r)) (throw (ex-info "Generation incomplete" (dissoc r :text))))
                  (let [form (edn/read-string text)
                        _ (validate-command! form)
                        [op target arg :as command] (first (evaluate! s "w0" form))]
                    (case op
                      world:inspect [w (inspect! s target)]
                      world:spawn [w {:child (fork! s target false)}]
                      world:forget [w {:masked-in (fork! s target true)}]
                      world:neighbors [w (neighbors s target)]
                      run:inspect [w (or (:result (get @(:runs s) target)) "Unknown run")]
                      world:rewrite (let [c (rewrite! s target arg)] [c {:child c :source (inspect! s c)}])
                      world:run [w (run-case! s target arg emit cancelled?)]
                      (throw (ex-info "Unknown tool" {:command command}))))
                  (catch Exception e [w {:error (.getMessage e) :finish (:finish-reason r) :answer-characters (count text)}]))]
            (emit "Tool result" (pr-str result))
            (recur active (conj log [text result]) (inc i))))))))

(defn primitive-bindings []
  (let [interpreter
        (reify ops/EffectInterpreter
          (interpret-effect! [_ owner context source emit!]
            (let [rows (atom [])
                  record (fn [label text]
                           (let [entries (swap! rows conj {:label label :text (str (java.time.Instant/now) "\n" text)})]
                             (host/publish-input! owner
                               (fn [current]
                                 [(session/publication-input (session/binding-cell current 'world-events)
                                                             {:entries entries :pending false})]))))

                  job (future
                        (try (record "Heuristic" (pr-str source))
                             (experiment! source record (:cancelled? context))
                             (catch InterruptedException _)
                             (catch Exception e (record "Error" (str (ex-message e) " " (ex-data e))))
                             (finally (emit! "Experiment finished") ((:complete! context)))))]
              (fn [] (future-cancel job) {:status :closed}))))]
    (into (command-bindings) [['world:experiment (ops/async-op interpreter (fn [make] (make (fn [v] (ops/effect-output (definition (connected/payload v)))))))]
     ['world:view (data/observation-operator 'world:view
                    (fn [_ [view inbox]]
                      (let [q (some-> inbox :car :payload str str/lower-case)]
                        (if (or (str/blank? q) (= "all" q)) view
                            (update view :entries #(filterv (fn [r] (str/includes? (str/lower-case (str (:label r) " " (:text r))) q)) %)))))
                    identity (fn [_ _ _] []) false)]])))
