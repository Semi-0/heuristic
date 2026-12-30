(ns search.tree
  "Record the decision prefixes actually visited by one situation-based DDB run."
  (:require [clojure.string :as str]
            [search.hypotheses :as hypo]))

(defn- named-values [state values]
  (let [names (get-in state [:test :names])]
    (into [] (for [{:keys [cell]} (:choices state) :when (contains? values cell)]
               [(get names cell) (get values cell)]))))

(defn record-run
  "Index actual solver continuation events by ordered decision prefix. Capture
   the proof passed to learning after a direct conflict or matched on reuse."
  [stages initial run]
  (let [events (into {} (for [[status f] stages] [(:compiler-2/declaration-id f) status]))
        nodes (volatile! {}) order (volatile! []) failed-path (volatile! nil)
        proof (fn [state]
                (let [{:keys [literals context]} (:proof state)]
                  {:literals (named-values state literals) :context context}))
        observe (fn [event state]
                  (when-let [status (events event)]
                    (if (= status :learn)
                      (when-let [path @failed-path]
                        (vswap! nodes assoc-in [path :nogood] (proof state))
                        (vreset! failed-path nil))
                      (let [path (named-values state (:assignment state))]
                        (when-not (contains? @nodes path) (vswap! order conj path))
                        (when (= status :conflict) (vreset! failed-path path))
                        (vswap! nodes assoc path
                                (cond-> {:path path :status status}
                                  (= status :pruned) (assoc :nogood (proof state))
                                  (= status :conflict)
                                  (assoc :conflicts (hypo/conflicts (:situation state) (:test state)))))))))
        result (run observe)]
    (assoc result :tree (mapv @nodes @order)
           :nogoods (->> (:knowledge result)
                         (map (fn [[literals context]]
                                {:literals (named-values initial literals) :context context}))
                         (sort-by (comp pr-str :literals))
                         vec))))

(defn- literal-text [[choice label]] (str choice " = " (pr-str label)))

(defn- nogood-text [{:keys [literals context]}]
  (str "nogood {" (str/join ", " (map literal-text literals)) "}"
       (when (seq context) (str " with " (count context) " fixed support(s)"))))

(defn drawing [nodes]
  (let [children (group-by #(pop (:path %)) (filter #(seq (:path %)) nodes))]
    (letfn [(lines [path prefix]
              (let [xs (children path)]
                (mapcat (fn [i {:keys [path status nogood]}]
                          (let [last? (= (inc i) (count xs))]
                            (cons (str prefix (if last? "└─ " "├─ ") (literal-text (peek path))
                                       " · " (name status) (when nogood (str " · " (nogood-text nogood))))
                                  (lines path (str prefix (if last? "   " "│  "))))))
                        (range) xs)))]
      (str/join "\n" (cons "Root situation" (lines [] ""))))))

(defn- escape-text [v]
  (str/escape (str v) {\& "&amp;" \< "&lt;" \> "&gt;" \" "&quot;" \' "&#39;"}))

(defn html [{:keys [status tree tells recoveries answers]}]
  (let [children (group-by #(pop (:path %)) (filter #(seq (:path %)) tree))]
    (letfn [(branch [{:keys [path status conflicts nogood]}]
              (let [[choice label] (peek path)]
                (str "<li><span class=\"node\"><b>" (escape-text choice) " = " (escape-text label)
                     "</b> <small class=\"" (name status) "\">" (name status) "</small>"
                     (apply str (for [{:keys [requirement operands result]} conflicts]
                                  (str "<br><code>" (escape-text requirement) "</code> &rarr; "
                                       (escape-text result)
                                       (when (seq operands) (str " &middot; " (escape-text (pr-str operands)))))))
                     (when nogood (str "<br><code>" (escape-text (nogood-text nogood)) "</code>"))
                     "</span>" (subtree path) "</li>")))
            (subtree [path] (when-let [xs (seq (children path))]
                              (str "<ul>" (apply str (map branch xs)) "</ul>")))]
      (str "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
           "<title>Lain · DDB search tree</title><style>"
           "body{font:16px/1.45 system-ui,sans-serif;color:#232523;background:#faf9f5;margin:2em auto;padding:0 1em;max-width:60em}"
           "h1{font:2.5em Georgia,serif;margin:0}ul{list-style:none;padding-left:1.5em;margin:0}li{position:relative;padding:.25em 0 .1em 1em;border-left:1px solid #999}"
           "li:before{content:'';position:absolute;left:0;top:1.2em;width:.8em;border-top:1px solid #999}"
           ".node{display:inline-block;background:white;border:1px solid #ccc;padding:.25em .6em;border-radius:.3em}"
           "small{text-transform:uppercase;letter-spacing:.05em}.answer{color:#176037}.conflict,.error{color:#9e3327}code{font-size:.87em}</style>"
           "<main><h1>DDB search tree</h1><p>" (escape-text (name status)) " · " tells
           (if (= 1 tells) " tell · " " tells · ") recoveries
           (if (= 1 recoveries) " recovery · " " recoveries · ") (count answers) (if (= 1 (count answers)) " answer</p>" " answers</p>")
           "<b>Root situation</b>" (subtree []) "</main></html>"))))
