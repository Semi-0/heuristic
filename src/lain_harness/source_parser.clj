(ns lain-harness.source-parser
  "Native incremental source reader. Cursor mutation is invocation-local; no persistent state or IO."
  (:require [clojure.edn :as edn] [clojure.string :as str]
            [edamame.core :as edamame]
            [propagators.compiler-2.runtime.session.program.source :as source])
  (:import [java.io PushbackReader StringReader]))
(defn- incomplete? [e]
  (some #(str/includes? (or (ex-message %) "") "EOF")
        (take-while some? (iterate ex-cause e))))
(defn- bracket-message [document offset normalized incomplete?]
  ;; Use the indexed reader only to explain a native reader failure. Mask the
  ;; admitted prefix so that positions and excerpts refer to the original draft.
  (let [prefix (str/replace (subs document 0 offset) #"[^\r\n]" " ")]
    (try
      (edamame/parse-string (str prefix normalized) {:quote true})
      nil
      (catch clojure.lang.ExceptionInfo error
        (let [{:keys [row col] opened :edamame/opened-delimiter
               expected :edamame/expected-delimiter loc :edamame/opened-delimiter-loc} (ex-data error)
              line (when (pos-int? row) (get (str/split document #"\r\n|\r|\n" -1) (dec row)))
              index (when (pos-int? col) (dec col))
              found (get line index)
              opener (when (:row loc)
                       (format "opened `%s` at line %d, column %d" opened (:row loc) (:col loc)))
              hint (cond
                     (and incomplete? opener (#{"(" "[" "{"} opened))
                     (format "Missing `%s` for %s. Add `%s` at the end of the form." expected opener expected)

                     (and (not incomplete?) (contains? #{\) \] \}} found)
                          (contains? (ex-data error) :edamame/expected-delimiter))
                     (if opener
                       (format "Unexpected `%s`. Expected `%s` for %s." found expected opener)
                       (format "Unexpected `%s` with no matching opener. Remove this delimiter." found)))]
          (when (and hint line index (<= index (count line)))
            (let [start (max 0 (- index 90))
                  end (min (count line) (+ index 65))
                  excerpt (subs line start end)
                  indent (str/replace (subs line start index) #"[^\t]" " ")]
              (format "line %d, column %d. %s\n%s\n%s^" row col hint excerpt indent))))))))

(defn read-next-at
  "Read one form starting at offset. Report failing positions in the supplied document."
  [document offset finish?]
  (let [text (subs document offset)
        normalized (str/replace text #"(\(\s*)::(?=\s)" "$1zz")
        position (atom 0)
        reader (proxy [PushbackReader] [(StringReader. normalized)]
                 (read [] (let [c (proxy-super read)] (when (not= -1 c) (swap! position inc)) c))
                 (unread [c] (proxy-super unread (int c)) (swap! position dec)))
        eof (Object.)]
    (try
      (let [form (edn/read {:eof eof} reader) end @position]
        (cond
          (identical? eof form) {:empty? true}
          (or finish? (< end (count text))
              (and (pos? end) (contains? #{\) \] \} \"} (nth text (dec end)))))
          (let [raw (subs text 0 end) forms (source/read-source-forms raw)]
            (when-not (= 1 (count forms)) (throw (ex-info "Expected one complete form" {})))
            {:source raw :form (first forms) :end (+ offset end)})
          :else nil))
      (catch Exception e
        (let [incomplete (boolean (incomplete? e))
              unmatched (str/starts-with? (or (ex-message e) "") "Unmatched delimiter")]
          (when-not (and incomplete (not finish?))
            (let [summary (if incomplete "Incomplete final Lain form" "Invalid Lain form")
                  detail (when (or incomplete unmatched)
                           (bracket-message document offset normalized incomplete))]
              (throw (ex-info (if detail (str summary " at " detail)
                                (str summary ". " (ex-message e)))
                              {:buffer text} e)))))))))

(defn read-next [text finish?]
  (read-next-at text 0 finish?))
