# Controlled self-improvement

Run `./run.sh example improve` to execute the [two-round simulation](../examples/improve.lain). The [continuation tests](../tests/flow_test.clj) check all three returned histories. Both candidate pairs use the same structure.

```scheme
(recover
  (then (either improve-search improve-reasoning) evaluate-candidate)
  reconsider)
```

An accepted state contains all prior score inputs. Proposers write distinct hypothetical deltas to the same fresh cell in independent situations. The evaluator checks a strictly greater score in a normal arithmetic network. The success path retains the new evidence. Failure supplies a current observation to `reconsider`. [Explanation and backjump](ddb.md) remove the newest participating tell, returning the accepted prefix with a rejection label.

```text
baseline 10
 ├── search +1 → accepted 11
 │                ├── search −1 → rejected → keep 11
 │                └── reasoning +2 → accepted 13
 └── reasoning −2 → rejected → keep 10
```

Only an accepted first-round proposal enters round two. In FIFO completion order the result is `[[:rejected 1 10] [true 3 13] [:rejected 2 11]]`. The middle number is the retained action count, including the baseline. The rejected second-round delta cannot erase the previously accepted first-round delta or contaminate its sibling.

These inputs and arithmetic scores are scripted. This verifies branching and acceptance semantics. No model generated a proposal, no live repository changed and the result provides no estimate of real agent improvement.
