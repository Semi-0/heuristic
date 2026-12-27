(ns world.program
  "Source actions for pure compiler-2 sessions. All imports are supplied up front."
  (:require [propagators.compiler-2.language.reader :as reader]
            [propagators.compiler-2.model.env :as env]
            [propagators.compiler-2.session :as session]
            [propagators.ids :as ids]))

(defn definition [op label expression]
  (when-not (and (string? label) (re-matches #"[A-Za-z_][A-Za-z0-9_?!:+*/<>=.-]*" label)
                 (string? expression) (= 1 (count (reader/source-forms expression))))
    (throw (ex-info "Expected a binding name and one Lain expression" {})))
  {:op op :name label :source (str "(define " label " " expression "\n)")})

(defn- file-forms [text]
  (when-not (and (string? text) (<= 1 (count text) 32768))
    (throw (ex-info "Expected 1–32768 characters of Lain" {})))
  (let [xs (reader/source-forms text)]
    (when (some #{'load-lain 'load-primitive-environment}
                (tree-seq coll? seq xs))
      (throw (ex-info "Imports require a host-provided library" {})))
    xs))

;; Constructed by the isolated compiler from supplied text. A plain vector
;; or map in a world:load action is never a multi-file declaration.
(deftype Declaration [files parsed])

(defn declaration [files]
  (when-not (and (vector? files) (<= 2 (count files) 3))
    (throw (ex-info "Expected two or three source files" {})))
  (Declaration. files (vec (mapcat file-forms files))))

(defn forms [text]
  (if (instance? Declaration text)
    (.-parsed ^Declaration text)
    (file-forms text)))

(defn names [text]
  (vec (for [f (forms text) :when (and (seq? f) (= 'define (first f)))]
         (str (second f)))))

(defn link
  "Link ordered [label source] modules in sibling OpenSession frames.
   One shared cell per top-level definition, including forward references.
   The last form can be the result. Return [unsampled session result file].
   When the parent comes from a session extension, rerun the base session
   first, then link these sources against its new environment."
  [s id modules]
  (when-not (and (vector? modules) (seq modules)
                 (every? #(and (vector? %) (= 2 (count %)) (string? (first %))) modules))
    (throw (ex-info "Expected named Lain modules" {})))
  (let [parsed (mapv (comp forms second) modules)
        program (apply concat parsed)
        definition? #(and (seq? %) (= 'define (first %)) (symbol? (second %)))
        names (map second (filter definition? program))]
    (when-not (and (every? definition? (butlast program))
                   (= (count names) (count (distinct names))))
      (throw (ex-info "Modules need distinct definitions before the final expression" {})))
    ;; Aliases name cells, never sampled values. Include a reference even
    ;; under a closure. The compiler still resolves local shadowing.
    (let [ports (into {} (for [sym names] [sym (env/cell-binding (ids/new-node-id))]))
          scope (fn [body]
                  (let [refs (distinct (filter #(and (symbol? %) (contains? ports %))
                                               (tree-seq coll? seq body)))]
                    {:parent (session/environment s)
                     :bindings (mapv (fn [sym] [sym (ports sym)]) refs)}))
          frames (mapv (fn [_] (ids/new-node-id)) modules)
          files (mapv (fn [i [label]] (format "%s/%08d-%s.lain" id i label)) (range) modules)
          extension (session/session-extension
                     {:id id :frames (zipmap frames (map scope parsed))
                      :targets (zipmap files frames)
                      :files (zipmap files (map second modules))})]
      [(session/extend-session s extension) (peek files)])))

(defn valid? [lookup {:keys [op source name] :as a}]
  (try
    (let [labels (names source)]
      (case op
        :load (and (= a {:op op :source source}) (not-any? lookup labels))
        (:define :rewrite)
        (and (= a {:op op :name name :source source})
             (= [name] labels) (= 1 (count (forms source)))
             (= (= op :rewrite) (boolean (lookup name))))
        false))
    (catch Exception _ false)))

(defn install
  "Declare a child scope. Return [OpenSession frame file] without sampling."
  ([s parent text] (install s parent (str "branch-" (random-uuid) ".lain") text))
  ([s parent file text]
   (forms text)
   ;; All files publish into one frame. A library may use an author
   ;; binding before the author defines it. Only assign local file IDs.
   (let [frame (ids/new-node-id)
         files (if (instance? Declaration text)
                 (mapv (fn [i body] [(str file "/" i ".lain") body])
                       (range) (.-files ^Declaration text))
                 [[file text]])
         next-session (session/extend-session
                       s (session/session-extension
                          {:id file :target frame :frames {frame {:parent parent :bindings []}}
                           :files (into {} files)}))]
     [next-session frame (first (peek files))])))
