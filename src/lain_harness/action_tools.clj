(ns lain-harness.action-tools
  "Optional provider syntax for a Heuristic session. No file or shell access.
   The result still enters the ordinary Lain compiler and session exports."
  (:require [clojure.data.json :as json]
            [clojure.string :as str]))

(def ^:private actions
  [{:name "read_file" :op 'file:read :args ["path"]
    :description "Read a checkout-relative file. You may group independent reads."}
   {:name "write_file" :op 'file:write :args ["path" "content"]
    :description "Replace a relative file with its full text. Group independent files if useful."}
   {:name "run_script" :op 'cli:run :args ["path"]
    :description "Run an existing .py or .sh checkout script. Give the relative path alone. Wait for writes first."}
   {:name "evaluate_lain" :args ["source"]
    :description "Compile executable Lain in this same session, e.g. (journal:index 0), (journal:read ID 0), (file:compile \"module.lain\") or (context:input :label result)."}
   {:name "finish" :op 'reply :args ["answer"]
    :description "Send your final answer after work and verification. Use this action alone."}])

(def ^:private by-name (into {} (map (juxt :name identity)) actions))

(def tools
  (mapv (fn [{:keys [name description args]}]
          {:type "function"
           :function {:name name :description description
                      :parameters {:type "object"
                                   :properties (zipmap args (repeat {:type "string"}))
                                   :required args :additionalProperties false}}})
        actions))

(def instructions
  "You are Heuristic in a Wired project checkout. Use the supplied functions to take the next executable step. They compile to Lain. Receipts return automatically in the session feedback. Use read_file for file:read, write_file for file:write, run_script for cli:run, and finish for reply. Use evaluate_lain for other session operations. Group independent reads or independent writes only. Wait for their receipts before running a script, then verify its result before finishing. To submit (reply VALUE), pass VALUE as the answer to finish. For a Wired graph action the answer is the requested JSON string.")

(defn decode-response [text]
  (json/read-str text :key-fn keyword :extra-data-fn json/on-extra-throw))

(def transport-settings {:tools tools :decode-response decode-response})

(defn- invalid! [reason]
  (throw (ex-info reason {:action-error reason})))

(defn- arguments [text]
  ;; All arguments are a single flat object of strings. Reject duplicate fields
  ;; instead of letting the last occurrence decide which path or bytes to use.
  (let [seen (volatile! #{})
        key-fn (fn [key]
                 (when (contains? @seen key) (invalid! "Repeated argument name."))
                 (vswap! seen conj key)
                 key)]
    (json/read-str text :key-fn key-fn :extra-data-fn json/on-extra-throw)))

(defn- action [{:keys [function type]}]
  (let [{:keys [name args op]} (by-name (:name function))
        values (arguments (:arguments function))]
    (when-not (and (= "function" type) name (map? values)
                   (= (set args) (set (keys values))) (every? string? (vals values)))
      (invalid! "Use one of the declared functions with exactly its required string arguments."))
    (when (str/blank? (values (first args)))
      (invalid! "Supply a nonempty path, source or final answer."))
    {:op op :path (values "path")
     :source (if op (pr-str (apply list op (map values args))) (values "source"))}))

(defn- independent? [batch]
  (or (= 1 (count batch))
      (every? #(= 'file:read (:op %)) batch)
      (and (every? #(= 'file:write (:op %)) batch)
           (apply distinct? (map #(str (.normalize (java.nio.file.Path/of ^String (:path %) (make-array String 0)))) batch)))))

(defn decode
  "Decode an entire completed batch or reject it without executing any prefix."
  [{:keys [kind finish-reason truncated? tool-calls]}]
  (try
    (when-not (and (= kind :reply) (= finish-reason "tool_calls") (false? truncated?)
                   (seq tool-calls) (= (range (count tool-calls)) (map :index tool-calls))
                   (every? #(and (string? (:id %)) (not (str/blank? (:id %)))) tool-calls)
                   (apply distinct? (map :id tool-calls)))
      (invalid! "Send a complete function call. Shorten the step if you reached the output limit."))
    (let [batch (mapv action tool-calls)]
      (when-not (independent? batch)
        (invalid! "Send only independent reads or writes to different files together. Run scripts and finish separately."))
      {:source (str/join "\n" (map :source batch))})
    (catch Exception e
      {:repair (or (:action-error (ex-data e)) "Use one complete JSON object of string arguments per function.")})))
