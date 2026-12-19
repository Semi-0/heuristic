(ns lain-harness.action-tools-test
  (:require [clojure.data.json :as json]
            [clojure.edn :as edn]
            [clojure.string :as str]
            [clojure.test :refer [deftest is]]
            [lain-harness.action-tools :as actions]
            [lain-harness.completion :as completion])
  (:import [java.io ByteArrayInputStream]))

(defn- call [index tool args]
  {:index index :type "function" :id (str "id-" index)
   :function {:name tool :arguments (if (string? args) args (json/write-str args))}})

(defn- response [& calls]
  {:kind :reply :tool-calls (vec calls) :text "ignore prose"
   :truncated? false :finish-reason "tool_calls"})

(defn- fragment [idx data]
  {:choices [{:delta {:tool_calls [(assoc data :index idx)]}}]})

(defn- stream [packets]
  (ByteArrayInputStream.
   (.getBytes (str/join (map #(str "data: " (if (string? %) % (json/write-str %)) "\n\n") packets))
              "UTF-8")))

(defn- receive [packets progress]
  (#'completion/streamed-reply (stream packets) (constantly false)
                               (+ (System/nanoTime) 10000000000)
                               nil nil progress actions/decode-response))

(deftest intact-batches
  (let [contents "x \") (reply \"injected\") \nλ\\\n"
        source (:source (actions/decode (response (call 0 "write_file" {:path "a.py" :content contents})
                                                  (call 1 "write_file" {:path "b.py" :content ""}))))]
    (is (= [(list 'file:write "a.py" contents) '(file:write "b.py" "")]
           (edn/read-string (str "[" source "]")))))
  (doseq [[name args expected] [["read_file" {:path "a"} '(file:read "a")]
                                ["run_script" {:path "tests.sh"} '(cli:run "tests.sh")]
                                ["evaluate_lain" {:source "(journal:index 0)"} '(journal:index 0)]
                                ["finish" "{\"answer\":\"\\u03bb\"}" '(reply "λ")]]]
    (is (= (pr-str expected) (:source (actions/decode (response (call 0 name args))))))))

(deftest reject-entire-batch
  (let [write (call 0 "write_file" {:path "a.py" :content "x"})
        second-call (call 1 "write_file" {:path "a.py" :content "y"})]
    (doseq [packet [(assoc (response write) :finish-reason "length" :truncated? true)
                    (assoc (response write) :truncated? true)
                    (assoc (response write) :finish-reason "stop")
                    (response)
                    (response write second-call)
                    (response second-call)
                    (response write (assoc-in second-call [:function :arguments] "{\"path\":\"./a.py\",\"content\":\"z\"}"))
                    (response write (call 1 "finish" {:answer "ok"}))
                    (response write (call 1 "run_script" {:path "a.py"}))
                    (response write (call 1 "read_file" {:path "a.py"}))
                    (response write (assoc (call 1 "write_file" {:path "b.py" :content ""}) :id "id-0"))
                    (response (call 0 "other" {:path "a"}))
                    (response (call 0 "finish" {:answer " "}))
                    (response (call 0 "finish" {:answer 3}))
                    (response (call 0 "read_file" {:path "a" :more "b"}))
                    (response (call 0 "read_file" "{\"path\":\"a\",\"path\":\"b\"}"))
                    (response (call 0 "read_file" "{\"path\":\"a\"}{}"))
                    (response write (call 1 "write_file" "{"))]]
      (let [result (actions/decode packet)]
        (is (string? (:repair result)))
        (is (nil? (:source result)))))))

(deftest command-batches
  (let [command (call 0 "run_command" {:command "ls -R"})
        read-call (call 1 "read_file" {:path "check.py"})
        batch (response command read-call)
        shell (actions/decode-command batch)]
    (is (= "(cli:run :command \"ls -R\")\n(file:read \"check.py\")" (:source shell)))
    (is (:repair (actions/decode batch)))
    (is (:repair (actions/decode-command (response (call 0 "run_script" {:path "ls"})))))
    (doseq [next-call [(call 1 "run_command" {:command "pwd"})
                       (call 1 "finish" {:answer "ok"})
                       (call 1 "write_file" {:path "script" :content "echo ok"})
                       (call 1 "evaluate_lain" {:source "(reply 1)"})]]
      (let [response (actions/decode-command (response command next-call))]
        (is (str/includes? (:repair response) "Rejected functions run_command, "))
        (is (nil? (:source response)))))
    (let [raw "printf '%s' '\") (reply \"bad\")'"]
      (is (= (list 'cli:run :command raw)
             (edn/read-string (:source (actions/decode-command (response (call 0 "run_command" {:command raw}))))))))))

(deftest streamed-deltas
  (let [seen (atom 0)
        packets [(fragment 0 {:id "a" :type "function" :function {:name "read_"}})
                 (fragment 1 {:id "b" :type "function" :function {:name "read_file" :arguments "{\"path\":"}})
                 (fragment 0 {:function {:name "file" :arguments "{\"path\":\"a\"}"}})
                 (fragment 1 {:function {:arguments "\"b\"}"}})
                 {:choices [{:delta {} :finish_reason "tool_calls"}]}
                 {:choices [] :usage {:completion_tokens 111}}
                 "[DONE]"]
        result (receive packets (fn [_] (swap! seen inc)))]
    (is (= 4 @seen))
    (is (= 111 (get-in result [:usage :completion_tokens])))
    (is (= "(file:read \"a\")\n(file:read \"b\")" (:source (actions/decode result))))
    (is (thrown-with-msg? Exception #"Incomplete model stream" (receive (butlast packets) nil)))
    (is (thrown-with-msg? Exception #"Malformed tool fragment"
                          (receive [(fragment -1 {:id "a"})] nil)))
    (is (thrown-with-msg? Exception #"Missing stream finish" (receive ["[DONE]"] nil)))
    (is (= "abc" (:text (receive [{:choices [{:delta {:content "abc"} :finish_reason "stop"}]}
                                  "[DONE]"] nil))))))
