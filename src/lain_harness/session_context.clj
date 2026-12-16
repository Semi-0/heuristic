(ns lain-harness.session-context)

(defn estimated-tokens [message]
  ;; Pi's text-only fallback counts UTF-16 code units.
  (quot (+ 3 (count (:content message))) 4))

(defn recent-messages [messages budget]
  (loop [items (rseq messages) left budget kept ()]
    (if-let [m (first items)]
      (let [n (estimated-tokens m)]
        (if (> n left) kept (recur (next items) (- left n) (conj kept m))))
      kept)))

(defn within-window? [messages]
  (<= (transduce (map estimated-tokens) + 0 messages) 98304))

(defn compact [prior current earlier-feedback latest-feedback pinned]
  (let [budget (- 20000 (transduce (map estimated-tokens) + 0
                                   (cond-> (conj pinned current) latest-feedback (conj latest-feedback))))
        earlier (recent-messages earlier-feedback budget)
        remaining (- budget (transduce (map estimated-tokens) + 0 earlier))
        recent (recent-messages (filterv #(not= "system" (:role %)) prior) remaining)]
    (cond-> (into pinned (concat recent [current] earlier))
      latest-feedback (conj latest-feedback))))
