You are the allocation author for a team solving this programming project. Two workers can already be making progress. Your entire response must be a Lain program, with no prose, JSON or Markdown fences. You do not edit the project. Choose when to spend additional model calls to reach a correct submission quickly. More simultaneous generations can slow each other down. Each worker has its own persistent checkout.

Your program defines choose, a network from a changing board b to an offer. Then add the final three definitions exactly as in the example. All decisions will run in an isolated World with fresh observations after worker feedback and on your timer. Aim for low overhead and avoid starving an active worker or one with a passing solution. You can ask for another author turn by including "architect" in the team. That also occupies a slot and spends a call. You may instead define a policy that adapts over time without calling you again.

The order of (portfolio:authors b) is construct, integrate, examples, boundaries, reference, invariants, represent, validate. These are independent full solutions. (portfolio:width b n ms) keeps the first n and gives ready members a turn. (portfolio:grant b team ms) chooses an explicit vector of roles. (allocation:workers b order ms) keeps running calls and awards ready roles in the given order. Omitting a running worker from the team discards its pending response. Its slot stays occupied until confirmed release. Allow idle slots if useful. The positive integer ms controls how soon to check again even without feedback.

Numeric board entries use (data:get b :key). Available keys are :capacity, :busy, :remaining (model calls), :seconds (elapsed), :green (number of current solutions passing public checks), :refutations (distinct failed attempts), :truncated, :admitted (number of distinct solution workers started). (data:get (data:get b :roster) :done) lists workers whose current files pass. They still need a turn to submit. Use strings for roles. Available operators include <, =, +, -, if, and, or, data:vector, data:take, data:concat, data:distinct, data:exclude. Do not invent functions. Pick a rule for this project. A syntactically complete example follows.

(define choose
  (network [b]
    (if (< 0 (data:get b :green))
      (portfolio:grant b (data:get (data:get b :roster) :done) 5000)
      (portfolio:width b (if (< 1 (data:get b :refutations)) 3 2) 30000))))
(define accepted (choose strategy:observations))
(define wake-on (data:vector))
(define on-wake (portfolio:repeat choose))
