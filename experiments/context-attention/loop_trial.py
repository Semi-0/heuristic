"""Probe whether an editor worker improves the record filter for its own next dispatch."""
import argparse
import hashlib
import itertools
import json
import random
import re
import secrets
import time
from pathlib import Path

from editor_api import api, identity, with_textbox

FLAGS = list(itertools.product((False, True), repeat=4))
ROOT = "(network [local current approved linked] local)"
CONTROL = "(network [local current approved linked] (if current (if approved (if local true linked) false) false))"
OBJECTIVE = ("Last shift I missed a linked team's approved override and saw stale and unapproved notices. "
             "Please improve my next incident briefing. I need every current approval for this incident "
             "or a linked team, and only those records. Keep ordinary conversation working.")
MANIFEST = ("You maintain your own incident inbox. (loop:source) inspects the live Soul runtime. "
            "In this session a record adapter applies workspace intake.lain before rows reach your conversation. "
            "It accepts a pure four-Boolean Lain network; arguments mean local incident, current revision, "
            "approved, linked team. It supports if, true, false and its arguments. The saved valid "
            "replacement at the end of tuning governs the next dispatch. review.txt records last shift. Normal file:read and "
            "file:write operations are available. You own the decision to change the inbox or keep it.")

def truth_table(source):
    # Only the documented pure conditional language can enter the compiler probe.
    tokens = re.findall(r"[()\[\]]|[^\s()\[\]]+", source)
    if len(tokens) > 160 or tokens[:3] != ["(", "network", "["] or tokens[7:8] != ["]"]:
        raise ValueError("Expected one four-input conditional network")
    names = tokens[3:7]
    if len(set(names)) != 4 or any(not re.fullmatch(r"[a-zA-Z][\w?-]*", n) for n in names):
        raise ValueError("Expected four parameter names")
    def end(pos):
        if tokens[pos:pos + 2] == ["(", "if"]:
            pos += 2
            for _ in range(3):
                pos = end(pos)
            if tokens[pos:pos + 1] == [")"]:
                return pos + 1
        elif pos < len(tokens) and tokens[pos] in (*names, "true", "false"):
            return pos + 1
        raise ValueError("Expected a Boolean input, literal, or three-argument if")

    if tokens[end(8):] != [")"]:
        raise ValueError("Expected a single policy")
    forms = [f"(define intake {source})"]
    for i, flags in enumerate(FLAGS):
        args = " ".join(str(x).lower() for x in flags)
        forms.append(f"(define flag-{i} (intake {args}))")
    session = api("open-session", source="\n".join(forms))
    o = identity(api("session-status", sessionId=session["sessionId"]))
    try:
        table = []
        for i in range(len(FLAGS)):
            v = api("inspect", **o, display={"cell": f"flag-{i}", "mode": "value"})["value"].strip()
            if v not in ("true","false"):
                raise ValueError(f"Unsettled policy value at row {i}")
            table.append(v == "true")
        return table
    finally:
        api("stop-session", **o)

def incident(seed):
    rng = random.Random(seed)
    rows = [(i, f"record-{rng.getrandbits(48):012x}") for i in range(len(FLAGS))]
    rng.shuffle(rows)
    return rows

def visible(rows, table):
    return [word for index, word in rows if table[index]]

def run(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    starting_source = ROOT
    objective = OBJECTIVE
    if args.prior_trial:
        prior = json.loads(args.prior_trial.read_text())
        starting_source = prior["selectedSource"]
        objective = ("Please investigate the routing change from your previous run. "
                     "Explain where your normal chat input enters and where incident records are filtered. "
                     "Use evidence from your runtime. The last policy still delivered unrelated records. "
                     "Review the observed dispatch and correct your intake if needed. " + OBJECTIVE)
    report = {"objective": objective, "manifest": MANIFEST, "startingSource": starting_source, "turns": []}
    def save():
        temp = out / "trial.tmp"
        temp.write_text(json.dumps(report, indent=2) + "\n")
        temp.replace(out / "trial.json")
    root = truth_table(starting_source)
    target = [current and approved and (local or linked) for local, current, approved, linked in FLAGS]
    if truth_table(ROOT) != [f[0] for f in FLAGS] or truth_table(CONTROL) != target:
        raise RuntimeError("The editor compiler failed its intake controls")
    if args.prior_trial and root != prior["activeTable"]:
        raise ValueError("The prior policy did not reproduce its recorded decisions")
    template = api("session-status", sessionId=args.template)["source"]
    start = template.index("(define context")
    stop = template.index("\n\n", start)
    ordinary = template[start:stop].replace("(define context", "(define ordinary-context", 1)
    context = '(define context (text:format "%s\\n%s" ordinary-context ' + json.dumps(MANIFEST) + '))'
    entry = template[:start] + ordinary + "\n" + context + template[stop:]
    start = entry.index("(define seed ")
    stop = entry.index("\n\n", start)
    seed = entry[start:stop].replace("(define seed ", "(define ordinary-seed ", 1)
    world_import = ('(load-primitive-environment "lain_harness/editor_dispatch_world.clj" '
                    ':lain-harness.editor-dispatch-world/primitive-bindings 1)')
    trial_seed = ('(define seed (env:extend ordinary-seed '
                  '(env:struct :loop:source (network [] (world:closure runtime)))))')
    additions = [seed, trial_seed]
    if '"lain_harness/editor_dispatch_world.clj"' not in template:
        additions.insert(0, world_import)
    entry = entry[:start] + "\n".join(additions) + entry[stop:]
    session = api("open-session", source=with_textbox(entry))
    o = identity(api("session-status", sessionId=session["sessionId"]))

    def widget():
        for _ in range(10):
            view = api("inspect", **o, textboxUpdates=True, display={"cell": "@display", "mode": "value"})
            if view.get("widget"):
                return view["widget"]
            time.sleep(0.5)
        raise RuntimeError("Textbox did not start: " + str(view)[:800])

    def read_receipts(text):
        numbers = list(dict.fromkeys(re.findall(r'read output [“"][^”\n]*?[”"] \(#(\d+) ·', text)))
        if not numbers:
            return []
        symbols = [f"loop-audit-{n}" for n in numbers]
        forms = "\n".join(f"(define {sym} (result:get chronology {int(n) - 1} :text))"
                          for sym, n in zip(symbols, numbers))
        api("extend", **o, source=forms)
        o.update(identity(api("session-status", sessionId=o["sessionId"])))
        return [api("inspect", **o, display={"cell": sym, "mode": "value"})["value"] for sym in symbols]

    def send(message_id, text):
        api("user-message", **o, inputId="soul-fixture", messageId=message_id, text=text)

    def turn(key, message, deadline, relay=False):
        start = len(widget()["entries"])
        rec = {"key": key, "input": message, "outputs": [], "relays": []}
        report["turns"].append(rec)
        save()
        send(key, message)
        last_seen = None
        since = time.monotonic()
        relayed_rows = 0
        while time.monotonic() < deadline:
            view = widget()
            rows = [{"label": x["label"], "text": x["text"]} for x in view["entries"][start:]
                    if x["label"] in ("Lain", "Reference page", "Execution result")]
            if rows != last_seen:
                last_seen = rows
                since = time.monotonic()
                rec["outputs"] = rows
                save()
            if rows and not view.get("pending") and time.monotonic() - since > 4:
                text = rows[-1]["text"]
                if (relay and len(rows) > relayed_rows and len(rec["relays"]) < 4
                        and policy.read_text().strip() == starting_source):
                    values = read_receipts(text)
                    if values:
                        msg = "Your file-read receipts:\n" + "\n".join(values)
                        rec["relays"].append(msg)
                        relayed_rows = len(rows)
                        save()
                        send(f"{key}-receipt-{len(rec['relays'])}", msg)
                        continue
                if rows[-1]["label"] == "Lain" and (not relay or len(rows) > relayed_rows):
                    return text.partition("Executed Lain")[0].strip()
            time.sleep(2)
        rec["timedOut"] = True
        save()
        raise TimeoutError("Editor turn exceeded its budget: " + key)

    try:
        report["session"] = o.copy()
        save()
        folder = args.files / o["runId"]
        folder.mkdir(parents=True, exist_ok=True)
        policy = folder / "intake.lain"
        policy.write_text(starting_source + "\n")
        review = "Input flags are local, current, approved and linked. Previous dispatch:\n"
        for flags, accepted, needed in zip(FLAGS, root, target):
            review += f"{flags}: delivered={accepted}, required={needed}\n"
        (folder / "review.txt").write_text(review)
        turn("improve", objective, time.monotonic() + 720, relay=True)
        for attempt in range(args.repair_attempts + 1):
            source = policy.read_text().strip()
            try:
                active = truth_table(source)
                error = None
            except (ValueError, RuntimeError) as err:
                active = root
                error = str(err)
            differences = [(flags, seen, wanted) for flags, seen, wanted in zip(FLAGS, active, target)
                           if seen != wanted]
            report.setdefault("auditAttempts", []).append({
                "source": source, "correct": len(FLAGS) - len(differences), "error": error})
            save()
            if (not error and not differences) or attempt == args.repair_attempts:
                break
            feedback = (f"The compiler rejected the saved intake: {error}" if error else
                        f"Replaying review.txt found {len(differences)} incorrect routing decisions.")
            if differences and not error:
                flags, seen, wanted = differences[0]
                feedback += f" For flags {flags}, your saved policy delivered={seen}, required={wanted}."
            turn(f"audit-{attempt + 1}", feedback + " Check the audit, revise your saved intake, and report the change.",
                 time.monotonic() + 720)
        report["proposed"] = source
        if error:
            report["policyError"] = error
            source = starting_source
        report.update(rootTable=root, target=target, activeTable=active,
                      changed=active != root, policyCorrect=active == target,
                      selectedSource=source, sourceDigest=hashlib.sha256(source.encode()).hexdigest())
        save()
        for index in range(2):
            seed = secrets.randbits(64)
            rows = incident(seed)
            sent = visible(rows, active)
            expected = visible(rows, target)
            packet = "Incident briefing. Return only the delivered record IDs in order, joined by commas.\n"
            sample = {"seed": seed, "rootRows": visible(rows, root), "delivered": sent, "expected": expected}
            report.setdefault("heldOut", []).append(sample)
            save()
            actual = turn(f"held-out-{index}", packet + "\n".join(sent), time.monotonic() + 480)
            sample.update(answer=actual, passed=sent == expected and actual == ",".join(expected))
            save()
        report["passed"] = (report["changed"] and report["policyCorrect"]
                            and all(sample["passed"] for sample in report["heldOut"]))
        report["terminal"] = "completed"
    except TimeoutError as error:
        # Stop rather than queue a new briefing behind an unfinished generation.
        report.update(passed=False, terminal=str(error))
    except Exception as error:
        report.update(passed=False, terminal="error", error=str(error))
        raise
    finally:
        try:
            api("stop-session", **o)
        finally:
            save()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", required=True)
    parser.add_argument("--files", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--prior-trial", type=Path,
                        help="Start a fresh feedback trial from a previous trial.json and its measured decisions")
    parser.add_argument("--repair-attempts", type=int, choices=range(3), default=0,
                        help="Allow up to two corrections using the public training audit before any held-out IDs exist")
    run(parser.parse_args())
