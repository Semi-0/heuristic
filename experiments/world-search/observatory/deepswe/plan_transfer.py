"""Check archived planner programs offline. No model, worker, lease or task launch."""
import argparse
from hashlib import sha256
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from audit_checkpoint_flash import History, audit, load, options, q, require
from audit_questions import patch_bytes
from measured_opening import other
from provider_control import save
from render_author_context import known_attempt


def inputs(root):
    archive = root/"flash"
    report = audit(archive)
    require(report == load(root/"flash-audit.json"), "Prior audit changed")
    template = Path(__file__).with_name("transfer.lain").read_text()
    require(template.count("DONOR") == 1, "Expected one lexical input")
    cases = []
    for i, row in enumerate(report["pairs"]):
        donor = row["checkpoint"]
        if not donor["admitted"]:
            require(donor["action"] == "retired" and not donor["sourceDigest"], "Unexpected missing plan")
            continue
        history = History(archive/str(i+1)/"checkpoint")
        event, = [e for e in history.events.values() if e["kind"] == "order" and e["role"] == "architect"]
        code = event["source"]
        board = event["decision"]["observations"]
        digest = sha256(code.encode()).hexdigest()
        shape = known_attempt(digest)
        require(digest == donor["sourceDigest"] and shape and shape["width"] == 1
                and donor["verified"] and donor["groups"] == [shape["workers"][:1]]
                and board["roster"]["ready"] == ["left", "tool", "late"]
                and [(e["source"], e["kind"]) for e in board["timeline"]]
                == [("session", "open"), ("right", "refutation")], "Unrecognized donor")
        # No target results, role order from the audit, or reference patches enter the evaluator.
        cases.append(dict(donor=i+1, board=board, direct=code, wrapped=template.replace("DONOR", code)))
    require([c["donor"] for c in cases] == [2,3,4,5], "Wrong coverage")
    return cases, report


def patch(i, role):
    name = options(i)[role]
    expr = q.CASES[i][2][q.NAMES.index(name)][0]
    diff = patch_bytes(expr)
    with TemporaryDirectory() as temp:
        repo = Path(temp)/"case"
        q.create(repo)
        q.control.git(repo, "apply", "--check", "-", data=diff)
        q.control.git(repo, "apply", "-", data=diff)
        answer = (repo/"answer.py").read_bytes()
        require(answer == q.body(expr), "Patch application mismatch")
        return dict(role=role, passed=q.valid(i, answer), digest=sha256(diff).hexdigest())


def reconcile(cases, report, results):
    require([c["donor"] for c in cases] == [r["donor"] for r in results], "Missing proposals")
    pairs = []
    for case, result in zip(cases, results, strict=True):
        i = case["donor"]-1
        j = other(i)
        target = report["pairs"][j]["checkpoint"]
        digest = sha256(case["direct"].encode()).hexdigest()
        expected = known_attempt(digest)["workers"]
        require(result["direct"]["open"] == result["wrapped"]["open"] == expected[:1]
                and result["direct"]["reject"] == expected[1:2], "Primary plan changed")
        require(result["wrapped"]["reject"] == (expected[1:2] or
                [r for r in ("tool","late") if r != expected[0]]), "Wrong recovery")
        prior = patch(j, "right")
        require(not prior["passed"] and prior["digest"] == target["firstDigest"], "Different rejection")
        pair = dict(donor=i+1, target=j+1, title=target["title"], source=digest, prior=prior)
        for arm in ("direct","wrapped"):
            steps = [patch(j, result[arm]["open"][0])]
            if not steps[0]["passed"]:
                for role in result[arm]["reject"]:
                    require(role in ("tool","late") and role != steps[0]["role"], "Repeated or idle choice")
                    steps.append(patch(j, role))
            success = steps[-1]["passed"]
            if success and target["verified"]:
                require(steps[-1]["digest"] == target["patch"], "Different reference solution")
            pair[arm] = dict(steps=steps, passed=success, matched=success and target["verified"])
        pairs.append(pair)
    return dict(pairs=pairs, totals={a:dict(passed=sum(p[a]["passed"] for p in pairs),
                matched=sum(p[a]["matched"] for p in pairs), checks=sum(len(p[a]["steps"]) for p in pairs))
                for a in ("direct","wrapped")})


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--results", type=Path)
    args = parser.parse_args()
    cases, report = inputs(args.archive)
    if args.results:
        require(cases == load(args.out/"inputs.json"), "Proposal inputs changed")
        summary = reconcile(cases, report, load(args.results))
        save(args.out/"comparison.json", summary)
        print(summary["totals"])
    else:
        save(args.out/"inputs.json", cases)
        print("Prepared", len(cases), "archived plans")
