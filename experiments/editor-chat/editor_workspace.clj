(ns lain-harness.editor-workspace
  "File and process effects available to one running Soul editor session."
  (:require [clojure.java.io :as io]
            [clojure.string :as str]
            [lain-harness.admission :as admission]
            [propagators.compiler-2.compiler.basis :as basis]
            [propagators.compiler-2.session :as session]
            [propagators.compiler-2.session.connected :as connected]
            [propagators.compiler-2.session.host :as host]
            [propagators.compiler-2.session.operators :as ops])
  (:import [java.nio.charset StandardCharsets]
           [java.nio.file Files LinkOption Path StandardCopyOption]
           [java.util.concurrent TimeUnit]))

(def ^:private limit 65536)

(defn- directory [run-id]
  (let [dir (io/file (System/getProperty "user.home") ".local/share/lain-soul-chat/files"
                     (str (java.util.UUID/fromString (str run-id))))]
    (Files/createDirectories (.toPath dir) (make-array java.nio.file.attribute.FileAttribute 0))
    (.toPath dir)))

(defn- location [^Path workspace path write?]
  (when-not (and (string? path) (re-matches #"[a-zA-Z0-9_-][a-zA-Z0-9._/-]*" path)
                 (every? #(and (seq %) (not (str/starts-with? % "."))) (str/split path #"/" -1)))
    (throw (ex-info "Expected a relative workspace filename" {})))
  (let [project? (str/starts-with? path "project/")
        root (if project? (.toPath (io/file (or (System/getenv "LAIN_RUNTIME_PROJECT_ROOT") "."))) workspace)
        relative (if project? (subs path 8) path)]
    (when (and project? (or write? (not (re-find #"\.(lain|md|txt)$" relative))))
      (throw (ex-info "Project access supports reading .lain, .md and .txt files" {})))
    (reduce (fn [^Path parent component]
              (let [p (.resolve parent ^String component)]
                (when (Files/isSymbolicLink p) (throw (ex-info "Symbolic links are outside the workspace" {})))
                p))
            root (str/split relative #"/"))))

(defn- read-text [^Path file]
  (when-not (Files/isRegularFile file (into-array LinkOption [LinkOption/NOFOLLOW_LINKS]))
    (throw (ex-info (str "Expected an existing regular file: " (.getFileName file)) {})))
  (with-open [in (Files/newInputStream file (make-array java.nio.file.OpenOption 0))]
    (let [bytes (.readNBytes in (inc limit))]
      (when (> (alength bytes) limit) (throw (ex-info "Text exceeds 64 KiB" {})))
      (String. bytes StandardCharsets/UTF_8))))

(defn- write-text! [^Path file text]
  (when-not (and (string? text) (<= (alength (.getBytes ^String text StandardCharsets/UTF_8)) limit))
    (throw (ex-info "Expected up to 64 KiB of text" {})))
  (let [parent (.getParent file)
        attrs (make-array java.nio.file.attribute.FileAttribute 0)]
    (Files/createDirectories parent attrs)
    (let [temp (Files/createTempFile parent ".write-" ".tmp" attrs)]
      (try (spit (.toFile temp) text :encoding "UTF-8")
           (Files/move temp file (into-array StandardCopyOption [StandardCopyOption/ATOMIC_MOVE
                                                                StandardCopyOption/REPLACE_EXISTING]))
           (finally (Files/deleteIfExists temp)))))
  (str (.getFileName file) " written"))

(defn- run-script! [^Path workspace path checkout?]
  (let [file (location workspace path false)
        executable (cond (str/ends-with? path ".sh") ["/bin/sh"]
                         (str/ends-with? path ".py") ["/usr/bin/python3" "-I"]
                         :else (throw (ex-info "CLI files must be .sh or .py" {})))
        _ (when-not (.isFile (.toFile file)) (throw (ex-info "Script file does not exist" {})))
        args (into ["prlimit" "--cpu=4" "--as=268435456" "--fsize=65536" "--"
                    "bwrap" "--unshare-all" "--die-with-parent" "--new-session" "--clearenv"
                    "--ro-bind" "/usr" "/usr" "--symlink" "usr/lib" "/lib" "--symlink" "usr/bin" "/bin"
                    "--dev" "/dev" "--proc" "/proc" "--tmpfs" "/tmp"
                    (if checkout? "--bind" "--ro-bind") (str workspace) "/work"
                    "--chdir" "/work" "--setenv" "PATH" (if checkout? "/wired:/usr/bin:/bin" "/usr/bin:/bin")]
                   (concat (when checkout? ["--ro-bind" "/bridge" "/bridge" "--ro-bind" "/wired/relay.py" "/wired/relay.py"
                                                   "--ro-bind" "/wired/git-remote-wired" "/wired/git-remote-wired"])
                           ["--" "/usr/bin/prlimit" "--nproc=16" "--"] executable [(str "/work/" path)]))
        log (java.io.File/createTempFile "soul-cli-" ".log")]
    (try
      (let [process (.start (doto (ProcessBuilder. ^java.util.List args)
                              (.redirectErrorStream true) (.redirectOutput log)))]
        (try
          (.close (.getOutputStream process))
          (if (.waitFor process 6 TimeUnit/SECONDS)
            (str "exit " (.exitValue process) "\n" (read-text (.toPath log)))
            (throw (ex-info "Script timed out after 6 seconds" {})))
          (finally (when (.isAlive process) (.destroyForcibly process) (.waitFor process)))))
      (finally (Files/deleteIfExists (.toPath log))))))

(defn- compile-file! [owner context file path target]
  (when-not (str/ends-with? path ".lain") (throw (ex-info "Expected a .lain file" {})))
  (let [id (basis/stable-node-id :editor/file (:id context))
        declaration (admission/declaration id (read-text file) target nil)
        receipt @(host/submit-extension! owner (session/session-extension declaration))]
    (if (= :admitted (:status receipt))
      (str "Compiled " path)
      (throw (ex-info (str "Compilation failed: " (or (:message receipt) (:error receipt) (:status receipt))) {})))))

(defn- perform! [checkout owner context op [path arg]]
  (let [workspace (or checkout (directory (:run-id context)))]
    (case op
      :read (read-text (location workspace path false))
      :write (write-text! (location workspace path true) arg)
      :cli (run-script! workspace path (some? checkout))
      :compile (compile-file! owner context (location workspace path false) path arg))))

(defn checkout-bindings [checkout]
  (let [interpreter
        (reify ops/EffectInterpreter
          (interpret-effect! [_ owner context [op args] emit!]
            (let [done (atom false)
                  task (future
                         (try
                           (when-not ((:cancelled? context))
                             (emit! (perform! checkout owner context op args)))
                           (catch InterruptedException _)
                           (catch Exception e (emit! (str "Tool error: " (ex-message e))))
                           (finally (reset! done true) ((:complete! context)))))]
              (fn [] (when-not @done (future-cancel task)) {:status :closed}))))]
    (mapv (fn [[sym op]]
            [sym (ops/async-op interpreter
                              (fn [make] (make (fn [& args]
                                                 (ops/effect-output [op (mapv connected/payload args)])))))])
          [['file:read :read] ['file:write :write] ['cli:run :cli] ['workspace:compile :compile]])))

(defn primitive-bindings [] (checkout-bindings nil))
