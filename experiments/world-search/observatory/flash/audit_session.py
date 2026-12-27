"""Read-only checks on finished solve sessions. Never invoke models or submitted code."""
import argparse
from collections import Counter, defaultdict, deque
import gzip
import json
from math import isclose
from pathlib import Path
from statistics import geometric_mean

import pilot_projects as a
from score import load, require, digest
from solve_timing import measure


def rows(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def read_traces(root):
    calls = defaultdict(dict)
    for path in (root / "model-traces").glob("*/*.json.gz"):
        with gzip.open(path) as src:
            item = json.load(src)
        kind = path.name.split(".")[1]
        entry = calls[item["requestId"]]
        require(kind in ("request", "response", "failure") and kind not in entry, "Repeated trace")
        entry[kind] = item
    for entry in calls.values():
        require("request" in entry and len(entry) <= 2 and
                len({item["call"] for item in entry.values()}) == 1, "Unpaired model trace")
    return calls


class Conversation:
    """Reconstruct the exact history after the two initial prompt messages."""
    def __init__(self):
        self.prefix = None
        self.entries = []
        self.feedback = 0
        self.seen = 0
        self.trimmed = 0

    def append(self, role, content):
        self.entries.append((dict(role=role, content=content), False))
        self.feedback += role == "user"

    def trim(self):
        require(self.prefix and len(self.entries) > 2 and
                len(json.dumps(self.prefix + [msg for msg, _ in self.entries])) > 108000,
                "Unexpected compaction")
        self.trimmed += sum(msg["role"] == "user" and not seen for msg, seen in self.entries[:2])
        del self.entries[:2]

    def sent(self, messages, system):
        if self.prefix is None:
            self.prefix = messages[:2]
        require(len(self.prefix) == 2 and self.prefix[0] == dict(role="system", content=system)
                and self.prefix[1]["role"] == "user" and messages[:2] == self.prefix,
                "Changed role prompt")
        require(messages[2:] == [msg for msg, _ in self.entries], "Context differs at transport")
        self.seen += sum(msg["role"] == "user" and not seen for msg, seen in self.entries)
        self.entries = [(msg, True) for msg, _ in self.entries]


def match_ledger(events, ledger, source, turns, slots):
    """Match the private grant to the anonymized reservation and its terminal receipt."""
    orders = [e for e in events if e["kind"] == "order"]
    roles = orders[0]["observations"]["roster"]["authors"] + ["architect"]
    aliases = {role: f"W{i}" for i, role in enumerate(roles, 1)}
    require(len(aliases) == len(roles) and ledger[0]["roles"] == list(aliases.values())
            and ledger[0]["action"] == "open" and orders[0]["source"] == source,
            "Unexpected initial policy or roster")
    scheduled = deque(e for e in orders if e["decision"]["status"] == "scheduled")
    live, draining, receipts, grants = set(), set(), {}, {}
    remaining = turns
    for i, row in enumerate(ledger):
        require(row["seq"] == i and row["capacity"] == slots, "Changed ledger sequence or capacity")
        if "receipt" in row:
            lease = tuple(row["receipt"])
            require(lease in live and row["action"] == ("retired" if lease in draining else "accepted"),
                    "Receipt does not match an active reservation")
            receipts[lease] = row["action"]
            live.remove(lease)
            draining.discard(lease)
        if row["action"] == "scheduled":
            order = scheduled.popleft()
            d = order["decision"]
            auth = order["role"] == "architect"
            require((auth or order is orders[0]) == (order["source"] is not None)
                    and row["wake"] == (order["source"] is None), "Changed continuation")
            proposal = dict(d["offer"])
            for field in ("team", "credits", "coverage"):
                if field in proposal:
                    proposal[field] = [aliases[x] for x in proposal[field]]
            tok = lambda pair: [pair[0], aliases[pair[1]]]
            require(row["proposal"] == proposal and row["idle"] == d["idle"]
                    and row["issued"] == [tok(x["request"]) for x in d["issued"]]
                    and row["cancel"] == [tok(x) for x in d["cancel"]]
                    and d["remaining"] == row["remaining"], "Order disagrees with ledger")
            for issue in d["issued"]:
                v, role = issue["request"]
                lease = (v, aliases[role])
                require(issue["role"] == role and role in order["ready"] and v == row["version"]
                        and role in d["offer"]["credits"] and role in d["offer"]["team"]
                        and (v, role) not in grants and all(w != lease[1] for _, w in live),
                        "Repeated or unauthorized grant")
                grants[(v, role)] = lease
                live.add(lease)
                remaining -= 1
        else:
            require(not row["issued"], "Grant outside an order")
        for token in map(tuple, row["cancel"]):
            require(token in live and token not in draining, "Cancellation for inactive lease")
            draining.add(token)
        require(remaining == row["remaining"] >= 0 and live == set(map(tuple, row["busy"]))
                and draining == set(map(tuple, row["draining"]))
                and slots >= row["idle"] == slots-len(live) >= 0, "Inconsistent slot balance")
    require(not scheduled, "Missing ledger decisions")
    return grants, receipts, remaining


def audit_assignment(path, task, traces, seen, source, turns, fixture=False):
    ev, ledger = rows(path/"events.jsonl"), rows(path/"leases.jsonl")
    info, slots = ev[0], task["slots"]
    result, frozen, package = [load(path/name) for name in ("result.json", "frozen.json", "package.json")]
    spec = a.wired.PROJECTS[task["project"]]
    case = a.actors.receipt_case(spec)
    require(info["task"] == task and info["limit"] == a.LIMIT and info["ports"] == [*case.scopes, "integration"]
            and info["start"] == result["start"] and ev[-1]["kind"] == "closed", "Wrong assignment")
    require(task.items() <= frozen.items() <= result.items() and a.wired.digest(package) == result["candidate"]
            and set(package) == set(a.actors.package(case)) and package["scheduler/__init__.py"] == case.driver,
            "Frozen package mismatch")
    for group, cases in [("public", case.cases), ("heldOut", a.wired.cases(spec, True))]:
        require(set(result[group]) == set(cases), "Incomplete grade")
        for port, grade in result[group].items():
            require(grade["total"] == (1 if fixture else len(cases[port]))
                    and 0 <= grade["passed"] <= grade["total"]
                    and (not grade["ok"] or grade["passed"] == grade["total"]), "Inconsistent grade")
    ok = all(g["ok"] for group in ("public", "heldOut") for g in result[group].values())
    wall = result["seconds"]
    require(result["correct"] == ok and result["delivered"] == (ok and result["ready"] and wall <= a.LIMIT)
            and abs(result["end"]-info["start"]-wall) < .1 and ev[-1]["seconds"] <= wall <= result["includingGrading"],
            "Verdict or wall time mismatch")
    grants, receipts, remaining = match_ledger(ev, ledger, source, turns, slots)
    history, last, pending, replies = defaultdict(Conversation), {}, {}, {}
    issued, consumed, admitted, green, decisions = {}, set(), [], [], []
    current, checks, trials, failures = {}, defaultdict(dict), set(), set()
    awaiting, outcomes = set(), {}
    initial_team, previous_team = None, None
    counts, latencies, tickets = Counter(), [], {}
    prior_time = 0
    slot_seconds = 0
    first_request = None
    stub = a.wired.digest(a.actors.package(case))
    selected_proof = None
    program = None
    ids = set()
    for e in ev:
        k, role, t, uid = (e[x] for x in ("kind","role","seconds","id"))
        require(uid not in ids and last.get(role) == e["after"] and t >= prior_time, "Broken journal chain")
        ids.add(uid)
        slot_seconds += len(pending) * (t-prior_time)
        last[role], prior_time = uid, t
        counts[k] += 1
        if k == "admitted":
            require(role not in admitted and e["ceiling"] == slots, "Repeated admission")
            admitted.append(role)
        elif k == "feedback":
            history[role].append("user", e["text"])
        elif k == "compaction":
            history[role].trim()
        elif k == "order":
            d = e["decision"]
            counts["allocationSeconds"] += e["elapsed"]
            if role == "architect":
                require(e["source"] == program, "Revision differs from architect response")
                program = None
                counts["rejected" if d["status"] == "invalid" else "revisions"] += d["status"] in ("scheduled", "invalid")
            if d["status"] == "scheduled":
                counts["withdrawals"] += len(d["cancel"])
                counts["authoredGrants"] += len(d["issued"]) if counts["revisions"] else 0
                team = set(d["offer"]["team"]) - {"architect"}
                if initial_team is None:
                    initial_team = team
                if counts["revisions"]:
                    counts["solverTeamChanges"] += team != previous_team
                    counts["newSolverGrants"] += sum(
                        x["role"] != "architect" and x["role"] not in initial_team for x in d["issued"])
                previous_team = team
                counts["idleOrders"] += int(d["idle"] > 0)
                decisions.append(dict(at=t, version=d["observations"]["turn"], revision=counts["revisions"],
                                      team=d["offer"]["team"], issued=[x["role"] for x in d["issued"]],
                                      idle=d["idle"], cancel=d["cancel"],
                                      refutations=e["observations"]["refutations"], green=e["observations"]["green"]))
        elif k == "model_request":
            if first_request is None:
                first_request = t
            token = tuple(e["lease"])
            require(token in grants and token[1] == role and uid not in seen and token not in issued
                    and role not in pending and (role == "architect" or role in admitted), "Unlicensed model call")
            seen.add(uid)
            issued[token] = uid
            pending[role] = e
            require(len(pending) == e["occupied"] <= slots and abs(e["deadline"]/1000-info["start"]-a.LIMIT) < .1,
                    "Request budget mismatch")
            counts["authorRequests"] += role == "architect"
            counts["peak"] = max(counts["peak"], len(pending))
            if uid in traces:
                body = traces[uid]["request"]["request"]
                require(body["model"] == a.solve.pilot.MODEL and body["temperature"] == 1 and body["stream"]
                        and body["max_tokens"] == 8192 and body["chat_template_kwargs"] ==
                        {"enable_thinking": True, "reasoning_effort": "xhigh"}, "Model settings changed")
                history[role].sent(body["messages"], a.AUTHOR_PROMPT if role == "architect" else a.OS_PROMPT)
        elif k in ("model_response", "retired"):
            req = pending.pop(role)
            token = tuple(req["lease"])
            require(req["id"] == e["request"] and receipts.get(grants[token]) ==
                    ("retired" if k == "retired" else "accepted"), "Consumed an unconfirmed reply")
            consumed.add(req["id"])
            raw = traces[req["id"]]["response"]["response"]
            if k == "retired":
                require(e["lease"] == req["lease"], "Wrong retirement")
                continue
            require(raw["finish-reason"] == e["finish"] and raw.get("usage") == e["usage"]
                    and raw["kind"] == e["outcome"] == "reply", "Transport result mismatch")
            history[role].append("assistant", raw.get("text") or "[empty response]")
            latencies.append(e["queue"]/1e9)
            counts["tokens"] += (e["usage"] or {}).get("total_tokens", 0)
            if role == "architect":
                program = (raw.get("text") or "").strip() if e["finish"] == "stop" and not raw.get("truncated?") else ""
            else:
                replies[role] = a.parse(raw)
        elif k == "command":
            require(replies.pop(role) == {"command":e["command"]}, "Command differs from response")
        elif k == "observation":
            require(e["changed"] == (e["candidate"] != current.get(role, stub)), "Incorrect edit flag")
            current[role] = e["candidate"]
            if e["changed"]:
                checks[role].clear()
        elif k in ("check", "receipt"):
            key = e["candidate"], e["port"]
            require(e["port"] in info["ports"] and e["candidate"] == current.get(role, stub),
                    "Wrong check target")
            if k == "check":
                require(e["cached"] == (key in trials), "Check reuse mismatch")
                require((role, key) not in awaiting, "Duplicate pending check")
                awaiting.add((role, key))
                trials.add(key)
            else:
                require((role, key) in awaiting, "Unrequested check")
                awaiting.remove((role, key))
                require(outcomes.setdefault(key, e["outcome"]) == e["outcome"], "Inconsistent cached receipt")
                checks[role][e["port"]] = e["outcome"]
        elif k == "ready":
            require(replies.pop(role) == {"ready": True} and e["candidate"] == current.get(role, stub),
                    "Missing explicit handoff")
        elif k == "policy":
            counts["otherPolicySeconds"] += e["elapsed"]
            if e["decision"]["effect"] in ("verified", "deliver"):
                require(set(checks[role]) == set(info["ports"]) and all(v["ok"] for v in checks[role].values()),
                        "Inadequate public evidence")
                green.append((role, current[role], t))
                if e["decision"]["effect"] == "deliver":
                    selected_proof = (role, current[role])
                    public = {port: {k:v for k,v in grade.items() if k != "failures"}
                              for port, grade in checks[role].items()}
                    require(public == result["public"], "Selected receipts differ from frozen public grade")
        elif k in ("seek", "resume"):
            state = e["state"]
            if k == "seek":
                require(state["limits"]["agents"] == slots, "Wrong capacity")
            else:
                args = e["input"]
                old = tickets[args["ticket"]]
                if not args["value"]:
                    retry, = state["pending"]
                    require(args["experiment"] not in failures and retry["checkpoint"] == old["checkpoint"]
                            and retry["ticket"] != old["ticket"] and retry["kind"] == "repair", "Invalid backjump")
                    failures.add(args["experiment"])
            tickets = {x["ticket"]:x for x in state["pending"]}
        elif k in ("backjump", "known"):
            require(e["candidate"] in failures and any(not r["ok"] for r in checks[role].values()),
                    "Missing failed evidence")
        elif k == "verified":
            require(selected_proof == (result["winner"], result["candidate"])
                    and e["proof"]["premise-count"] == ledger[-1]["premise-count"] == 2 and not tickets
                    and ledger[-1]["action"] == "verified", "Incomplete proof")
        elif k == "selection":
            require(e["winner"] == result["winner"] and e["candidate"] == result["candidate"]
                    and e["ready"] == result["ready"] and set(e["outstanding"]) ==
                    {req["id"] for req in pending.values()}, "Selection mismatch")
    require(set(grants) == set(issued) and set(issued.values())-consumed == {req["id"] for req in pending.values()}
            and first_request == result["firstRequest"],
            "Unreconciled dispatches")
    require(len(set(issued.values()) & traces.keys()) == result["requests"] and counts["selection"] == 1
            and counts["verified"] == int(result["ready"]) and admitted == result["workers"]
            and turns == result["turns"] == remaining + len(issued) and result["remaining"] == remaining
            and len(failures) == counts["backjump"] and result["measurements"] == len(trials), "Summary mismatch")
    for field, event in {"backjumps":"backjump", "consumed":"model_response", "feedback":"feedback",
                         "peakOutstanding":"peak", "authorRequests":"authorRequests", "revisions":"revisions",
                         "rejected":"rejected", "withdrawals":"withdrawals", "submissions":"ready"}.items():
        require(result[field] == counts[event], "Wrong total for "+field)
    require(isclose(result["allocationSeconds"], counts["allocationSeconds"]) and
            isclose(result["policySeconds"], counts["allocationSeconds"]+counts["otherPolicySeconds"]),
            "Wrong policy duration")
    timing = dict(freeze=wall, graded=result["includingGrading"], setup=first_request,
                  clientSlotSeconds=slot_seconds, unusedClientSlotSeconds=slots*prior_time-slot_seconds,
                  firstPublic=green[0][2] if green else None, maxReplyWait=max(latencies, default=0))
    if result["ready"]:
        winner = (result["winner"], result["candidate"])
        selected = min(t for who, key, t in green if (who,key) == winner)
        ready = max(e["seconds"] for e in ev if e["kind"] == "ready" and (e["role"], e["candidate"]) == winner)
        timing.update(selectedPublic=selected, submit=ready, handoff=wall-selected)
    counts["feedbackSeen"] = sum(h.seen for h in history.values())
    counts["unseenTrimmed"] = sum(h.trimmed for h in history.values())
    counts["authorFeedback"] = history["architect"].feedback
    counts["authorFeedbackSeen"] = history["architect"].seen
    return dict(block=task["block"], delivered=result["delivered"], correct=ok, timing=timing,
                counts=dict(counts), outstanding=len(pending), orders=decisions, winner=result["winner"],
                timeline=measure(ev, traces, result))



def compare(results, baseline, metric="seconds"):
    """Match by project AND repetition. Never impute a time for a failure."""
    controls = {r["block"]:r for r in baseline}
    require(len(controls) == len(baseline) and {r["block"] for r in results} == set(controls)
            and len(results) == len(controls), "Mismatched control blocks")
    matches = [(r, controls[r["block"]]) for r in results
               if r["delivered"] and controls[r["block"]]["delivered"]]
    ratios = {r["block"]: b[metric]/r[metric] for r,b in matches}
    return dict(metric=metric, delivered=sum(r["delivered"] for r in results),
                baselineDelivered=sum(b["delivered"] for b in baseline), blocks=len(results),
                paired=len(matches), wins=sum(v>1 for v in ratios.values()), ratios=ratios,
                speedup=geometric_mean(ratios.values()) if ratios else None,
                sessionSeconds=sum(r[metric] for r,b in matches),
                baselineSeconds=sum(b[metric] for r,b in matches))


def audit_fixture(root):
    traces, seen = read_traces(root), set()
    reports = {}
    for arm in ("pair", "expand", "authored"):
        path = root / ("1-aplenty-"+arm)
        task = dict(block="1-aplenty", project="aplenty", slots=4, arm=arm)
        reports[arm] = audit_assignment(path, task, traces, seen, (a.HERE/(arm+".lain")).read_text(),
                                        24, fixture=True)
    require(set(traces) == seen, "Unexpected fixture traces")
    return dict(mode="scripted controls", requests=len(seen), reports=reports)


def audit_campaign(root, pair_path, slots_path):
    terminal, plan = load(root/"terminal.json"), load(root/"plan.json")
    require(terminal["status"] == "complete", "No completed campaign")
    tasks = plan["tasks"]
    require(tasks and plan["seconds"] == a.LIMIT and plan["tokens"] == 8192
            and plan["model"] == a.solve.manifest()["model"] and plan["turns"] == a.TURN_LIMIT
            and tasks == [dict(t, arm="session") for t in a.protocol([tasks[0]["slots"]])],
            "Unexpected plan")
    require(digest(pair_path) == plan["baseline"] and digest(root/"strategy.lain") == plan["strategy"],
            "Changed baseline or source")
    for field, file in [("policy","policy.lain"), ("allocation","slots.lain"),
                        ("width","width.lain"), ("portfolio","portfolio.lain"),
                        ("author","architect.md"), ("adapter","pilot_projects.py")]:
        require(digest(a.HERE/file) == plan[field], "Use the measured version of "+file)
    strategy = (root/"strategy.lain").read_text()
    traces, seen, reports, results = read_traces(root), set(), [], []
    samples = rows(root.parent/"metrics.jsonl")
    for task in tasks:
        path = root/(task["block"]+"-"+task["arm"])
        report = audit_assignment(path, task, traces, seen, strategy, plan["turns"])
        result = load(path/"result.json")
        telemetry = [s for s in samples if result["start"] <= s["at"] <= result["end"] and "error" not in s]
        report["sampleCount"] = len(telemetry)
        report["samplePeaks"] = {key:max((s[key] for s in telemetry), default=None)
                                 for key in ("num_requests_running","num_requests_waiting","temperature")}
        reports.append(report)
        results.append(result)
    require(traces.keys() <= seen and results == terminal["results"] == load(root/"progress.json")["completed"]
            and terminal["comparisons"] == a.compare(results, pair_path), "Unexpected campaign records")
    require(isclose(terminal["completedWall"],sum(r["includingGrading"] for r in results))
            and isclose(terminal["cooldownSeconds"],sum(c["seconds"] for c in terminal["cooldowns"]))
            and [c["task"] for c in terminal["cooldowns"]] == tasks, "Wall accounting mismatch")
    pair, slots = load(pair_path), load(slots_path)
    require(pair["status"] == slots["status"] == "complete", "Missing historical controls")
    historical = load(a.ARCHIVE/"verified.json")["results"]
    controls = {k:[dict(v[k], block=block) for block,v in historical.items()]
                for k in ("legacy", "autolith")}
    for arm, archive in [("parallel", pair), ("slots4", slots), ("slots8", slots)]:
        controls[arm] = [r for r in archive["results"] if r["arm"]==arm]
    comparisons = {name:compare(results, baseline) for name,baseline in controls.items()}
    through_grade = {name:compare(results, baseline, "includingGrading") for name,baseline in controls.items()
                     if all("includingGrading" in row for row in baseline)}
    return dict(mode="recorded provider sessions", requests=len(seen), traced=len(traces),
                untracedAtShutdown=len(seen)-len(traces), assignments=reports, comparisons=comparisons,
                throughGrade=through_grade, wall=terminal["wall"], cooldown=terminal["cooldownSeconds"],
                graded=terminal["completedWall"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--fixture", action="store_true")
    parser.add_argument("--pair", type=Path)
    parser.add_argument("--slots", type=Path)
    args = parser.parse_args()
    if args.fixture:
        report = audit_fixture(args.root)
    else:
        if not (args.pair and args.slots):
            parser.error("Pass both historical terminal files with --pair and --slots")
        report = audit_campaign(args.root, args.pair, args.slots)
    print(json.dumps(report, indent=2, allow_nan=False))
