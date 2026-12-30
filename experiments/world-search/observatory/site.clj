(ns observatory.site
  "Standalone offline export and loopback-only read observer."
  (:require [clojure.edn :as edn]
            [clojure.java.io :as io]
            [clojure.string :as str]
            [observatory.trace :as trace])
  (:import [com.sun.net.httpserver HttpHandler HttpServer HttpExchange]
           [java.net InetSocketAddress]
           [java.nio.file Files StandardCopyOption]
           [java.util.concurrent Executors]))

(defn- resource [name] (slurp (io/resource (str "observatory/web/" name))))

(defn- embedded [runs]
  (str/replace (trace/encode runs) "<" "\\u003c"))

(defn html [runs]
  (-> (resource "index.html")
      (str/replace "/*STYLE*/" (resource "style.css"))
      (str/replace "/*SCRIPT*/" (resource "app.js"))
      (str/replace "/*RUNS*/" (embedded runs))))

(defn export! [path runs]
  (io/make-parents path)
  (spit path (html runs)))

(defn- publish! [file text]
  (let [temp (java.io.File/createTempFile ".snapshot" ".html" (.getParentFile file))]
    (try
      (spit temp text)
      (Files/move (.toPath temp) (.toPath file)
                  (into-array StandardCopyOption [StandardCopyOption/ATOMIC_MOVE
                                                 StandardCopyOption/REPLACE_EXISTING]))
      (finally (.delete temp)))))

(defn follow! [dir filename]
  ;; Same projection as SSE, also usable on a machine without TCP sockets.
  ;; Deliver JSON through a sandboxed sibling without sharing DOM access.
  (let [events (atom [])
        current (io/file dir "current.html")
        watch (io/file dir "watch.html")]
    (io/make-parents watch)
    (publish! watch (-> (html [])
                        (str/replace "<head>" "<head><meta name='watch' content='local'>")
                        (str/replace "default-src 'none'" "default-src 'none'; frame-src file:")))
    (fn [e]
      (let [run {:name filename :events (swap! events conj e)}]
        (publish! current
                  (str "<!doctype html><meta charset=utf-8>"
                       "<meta http-equiv='Content-Security-Policy' content=\"default-src 'none'; script-src 'unsafe-inline'\">"
                       "<script type='application/json' id='snapshot'>" (embedded [run]) "</script>"
                       "<script>parent.postMessage(document.getElementById('snapshot').textContent,'*')</script>"))))))

(defn files [dir]
  (->> (.listFiles (io/file dir))
       (filter #(and (.isFile %) (re-matches #"[0-9]+-[a-z-]+\.jsonl" (.getName %))))
       (sort-by #(.getName %) #(compare %2 %1))
       (take 24)))

(defn catalog [dir]
  (vec (keep (fn [f]
               (try (when-let [events (seq (trace/read-events f))]
                      {:name (.getName f) :events (vec events)})
                    ;; A record may still be flushing. Retry on the next poll.
                    (catch Exception _ nil))) (files dir))))

(defn- stream! [^HttpExchange exchange sample]
  (.set (.getResponseHeaders exchange) "Content-Type" "text/event-stream")
  (.sendResponseHeaders exchange 200 0)
  (with-open [out (io/writer (.getResponseBody exchange) :encoding "UTF-8")]
    (loop [previous nil tick 0]
      (let [[stamp read-data] (sample)
            changed (not= previous stamp)]
        (when (or changed (zero? (mod tick 30)))
          (.write out (if changed (str "data: " (trace/encode (read-data)) "\n\n") ": heartbeat\n\n"))
          (.flush out))
        (Thread/sleep 350)
        (recur stamp (inc tick))))))

(defn- events! [exchange dir]
  (stream! exchange
           #(vector (mapv (fn [file] [(.getName file) (.length file)]) (files dir))
                    (fn [] (catalog dir)))))

(defn handle! [^HttpExchange exchange dir]
  (try
    (.set (.getResponseHeaders exchange) "Cache-Control" "no-store")
    (.set (.getResponseHeaders exchange) "X-Content-Type-Options" "nosniff")
    (let [path (.getPath (.getRequestURI exchange))]
      (cond
        (not= "GET" (.getRequestMethod exchange)) (.sendResponseHeaders exchange 405 -1)
        (= path "/events") (events! exchange dir)
        (= path "/") (let [body (.getBytes (html (catalog dir)) "UTF-8")]
                       (.set (.getResponseHeaders exchange) "Content-Type" "text/html; charset=utf-8")
                       (.sendResponseHeaders exchange 200 (alength body))
                       (.write (.getResponseBody exchange) body))
        :else (.sendResponseHeaders exchange 404 -1)))
    (catch java.io.IOException _ nil)
    (finally (.close exchange))))

(defn serve! [dir port]
  (let [server (HttpServer/create (InetSocketAddress. "127.0.0.1" (int port)) 0)]
    (.createContext server "/" (reify HttpHandler (handle [_ exchange] (handle! exchange dir))))
    (.setExecutor server (Executors/newFixedThreadPool 12))
    (.start server)
    (println (str "Observing " dir " at http://127.0.0.1:" port))
    @(promise)))

(defn- read-view [file]
  (try
    (when (and (.isFile file) (<= (.length file) (* 2 1024 1024)))
      (let [view (edn/read-string (slurp file :encoding "UTF-8"))]
        (when (and (= 1 (:schema view)) (string? (:session view))
                   (pos-int? (:revision view)) (map? (:cell view)) (map? (:views view)))
          view)))
    (catch java.io.IOException _ nil)
    (catch RuntimeException _ nil)))

(defn- write-response! [^HttpExchange exchange status content-type body]
  (let [bytes (.getBytes ^String body "UTF-8")]
    (.set (.getResponseHeaders exchange) "Content-Type" content-type)
    (.sendResponseHeaders exchange status (alength bytes))
    (with-open [out (.getResponseBody exchange)] (.write out bytes))))

(defn start-views!
  "Serve exactly one explicitly selected view snapshot on loopback.
  Returns the listening port and a function that closes the server."
  [file port]
  (let [file (io/file file)
        renderer (io/file (or (System/getenv "LAIN_RENDERER_WEB_ROOT")
                              (str (System/getProperty "user.home") "/projects/lain-renderer/web")))
        assets {"/" ["live.html" "text/html"]
                "/style.css" ["style.css" "text/css"]
                "/live.js" ["live.js" "text/javascript"]
                "/vega.js" ["charts/dist/vega.js" "text/javascript"]}
        _ (doseq [[path [asset]] assets]
            (when-not (.isFile (io/file renderer asset))
              (throw (ex-info "Build the lain-renderer web assets before serving live views"
                              {:asset path :renderer (str renderer)}))))
        executor (Executors/newFixedThreadPool 12)
        server (HttpServer/create (InetSocketAddress. "127.0.0.1" (int port)) 0)]
    (.createContext
     server "/"
     (reify HttpHandler
       (handle [_ exchange]
         (try
           (.set (.getResponseHeaders exchange) "Cache-Control" "no-store")
           (.set (.getResponseHeaders exchange) "X-Content-Type-Options" "nosniff")
           (if (= "GET" (.getRequestMethod exchange))
             (let [path (.getPath (.getRequestURI exchange))]
               (if (= path "/live/events")
                 (stream! exchange #(let [view (read-view file)]
                                      [(when view [(:session view) (:revision view)]) (constantly view)]))
                 (if-let [[asset media-type] (get assets path)]
                   (write-response! exchange 200 (str media-type "; charset=utf-8")
                                    (slurp (io/file renderer asset) :encoding "UTF-8"))
                   (.sendResponseHeaders exchange 404 -1))))
             (.sendResponseHeaders exchange 405 -1))
           (catch java.io.IOException _ nil)
           (finally (.close exchange))))))
    (.setExecutor server executor)
    (.start server)
    {:port (.getPort (.getAddress server))
     :close (fn [] (.stop server 0) (.shutdownNow executor))}))

(defn -main [& args]
  (when-not (<= 1 (count args) 2)
    (throw (ex-info "Usage: observatory.site SNAPSHOT.edn [PORT]" {})))
  (let [[file port] args
        server (start-views! file (if port (Long/parseLong port) 8742))]
    (try
      (println "Observing live Lain views at" (str "http://127.0.0.1:" (:port server) "/"))
      @(promise)
      (finally ((:close server))))))
