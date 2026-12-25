(ns benchmarks.cases)

(def cases
  [{:case :pythagorean :n 5
    :expr "(= (+ (* a a) (* b b)) (* c c))"
    :valid? (fn [a b c] (= (+ (* a a) (* b b)) (* c c)))}
   {:case :irrelevant :n 3
    :expr "(= b 2)" :valid? (fn [_ b _] (= b 2))}
   {:case :unsatisfiable :n 3
    :expr "(> b (* b c))" :valid? (fn [_ b c] (> b (* b c)))}
   {:case :disjunction :n 3
    :expr "(or (= a b) (= b c))" :valid? (fn [a b c] (or (= a b) (= b c)))}
   {:case :multiple :n 2
    :expr "(and (= a 2) (and (= b 1) (= c 1)))"
    :valid? (fn [a b c] (= [2 1 1] [a b c]))}
   {:case :consistent :n 2
    :expr "(<= a (* b 2))" :valid? (fn [a b _] (<= a (* b 2)))}])

(defn domain [{:keys [n]}] (vec (range 1 (inc n))))

(defn oracle [{:keys [valid?] :as fixture}]
  (let [xs (domain fixture)]
    (vec (for [a xs b xs c xs :when (valid? a b c)] [a b c]))))

(defn source [{:keys [expr n]}]
  (str "(let-cell [a b c] "
       (apply str (for [x ["a" "b" "c"]] (str "(domain " x " (range 1 " n ")) ")))
       "(require " expr ") (solve ddb a b c))"))

(defn sound? [{:keys [outputs knowledge]} answers]
  (every? (fn [tuple]
            (let [assignment (zipmap outputs tuple)]
              (not-any? #(= % (select-keys assignment (keys %))) (keys knowledge))))
          answers))
