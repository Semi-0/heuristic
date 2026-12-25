(ns observatory.site
  "Standalone offline export and loopback-only read observer."
  (:require [clojure.java.io :as io]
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

(defn- events! [^HttpExchange exchange dir]
  (.set (.getResponseHeaders exchange) "Content-Type" "text/event-stream")
  (.sendResponseHeaders exchange 200 0)
  (with-open [out (io/writer (.getResponseBody exchange) :encoding "UTF-8")]
    (loop [previous nil tick 0]
      (let [stamp (mapv #(vector (.getName %) (.length %)) (files dir))
            changed (not= previous stamp)]
        (when (or changed (zero? (mod tick 30)))
          (.write out (if changed (str "data: " (trace/encode (catalog dir)) "\n\n") ": heartbeat\n\n"))
          (.flush out))
        (Thread/sleep 350)
        (recur stamp (inc tick))))))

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
