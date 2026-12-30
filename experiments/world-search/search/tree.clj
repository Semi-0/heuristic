(ns search.tree
  "Record the decision prefixes actually visited by one situation-based DDB run."
  (:require [clojure.string :as str]
            [propagators.compiler-2.session :as session]
            [search.adapter :as search]
            [search.hypotheses :as hypo]))

(defn run [s]
  (let [stages (into {} (for [[name state] {'classify :visited 'answer :answer 'ddb :conflict
                                             'reuse-nogood :pruned 'search:pending :pending
                                             'search:error :error}]
                          [(:compiler-2/declaration-id (session/binding-value s name)) state]))
        nodes (volatile! {}) order (volatile! []) prior search/*event*
        observe (fn [event data]
                  (prior event data)
                  (when-let [status (get stages event)]
                    (let [assignment (:assignment data)
                          test (:test data)
                          path (into [] (for [{:keys [cell]} (:choices data)
                                              :when (contains? assignment cell)]
                                          [(get (:names test) cell) (get assignment cell)]))
                          conflicts (when (= status :conflict) (hypo/conflicts (:situation data) test))]
                      (when-not (contains? @nodes path) (vswap! order conj path))
                      (vswap! nodes assoc path (cond-> {:path path :status status}
                                                 (seq conflicts) (assoc :conflicts conflicts))))))
        result (binding [search/*event* observe] (search/run s))]
    (assoc result :tree (mapv @nodes @order))))

(defn- escape-text [v]
  (str/escape (str v) {\& "&amp;" \< "&lt;" \> "&gt;" \" "&quot;" \' "&#39;"}))

(defn html [{:keys [status tree tells recoveries answers]}]
  (let [children (group-by #(pop (:path %)) (filter #(seq (:path %)) tree))]
    (letfn [(branch [{:keys [path status conflicts]}]
              (let [[choice label] (peek path)]
                (str "<li><span class=\"node\"><b>" (escape-text choice) " = " (escape-text label)
                     "</b> <small class=\"" (name status) "\">" (name status) "</small>"
                     (apply str (for [{:keys [requirement operands result]} conflicts]
                                  (str "<br><code>" (escape-text requirement) "</code> &rarr; "
                                       (escape-text result)
                                       (when (seq operands) (str " &middot; " (escape-text (pr-str operands)))))))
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
           " tells · " recoveries " recoveries · " (count answers) (if (= 1 (count answers)) " answer</p>" " answers</p>")
           "<b>Root situation</b>" (subtree []) "</main></html>"))))
