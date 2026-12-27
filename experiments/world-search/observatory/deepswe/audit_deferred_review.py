"""Check the deadline experiment from completed local receipts, without work dispatch."""
from pathlib import Path
import json
import sys


def load(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open() as f:
        return list(map(json.loads, f))


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def audit(root, earlier):
    for name in ("before", "after", "native", "controls", "final/after", "final/native", "final/controls"):
        end = load(root / (name+"-watchdog.json"))
        first = (root / (name+".log")).read_text().splitlines()[0]
        check("lain-test-"+end["token"]+".service" in first and end["finished"]
              and end["exit"] == 0 and not end["interrupted"] and not end["signals"], name)
    baseline, fixed, isolated = (rows(root / (p+".jsonl")) for p in ("before", "final/after", "final/native"))
    # Compare clock and lease behavior across both corrected modules.
    def drop_timings(seq):
        return [{k:v for k,v in row.items() if k != "reply"} for row in seq]
    for name, result in (("after", fixed), ("native", isolated)):
        check(drop_timings(rows(root / (name+".jsonl"))) == drop_timings(result), name)
    for records in [baseline, fixed]:
        check(records[-1] == {"status": "closed"}, "Ledger left open")
        issued = records[0]["issued"]
        check(len(issued) == 1 and issued[0]["role"] == "late", "Wrong first worker")
        ident = issued[0]["request"]
        check(records[1]["cancel"] == [ident] and records[2]["before-draining"] == [ident]
              and not records[2]["cancel"] and records[3] == dict(request=ident, status="retired"),
              "Withdrawal or retirement mismatch")
        check(not records[1]["issued"] and not records[2]["issued"], "Double booking")
        due = records[1]["at"]
        check(all(r["reply"]["brief"]["save-due-ms"][-1] == due
                  and (r["at"] < due or r["states"][-1] == "expired")
                  for r in records if "reply" in r), "Changed worker deadline")
    check(not baseline[4]["issued"] and baseline[4]["remaining"] == 2, "Baseline had a review")
    check([r["clock"][0] for r in fixed if "clock" in r] == [1,2,2,2,2], "Timeline replayed")
    check(fixed[0]["clock"][1] == fixed[1]["clock"][1] == fixed[2]["clock"][1] and
          fixed[4]["clock"][1] == fixed[4]["at"], "Deadline cursor")
    reviewer, = fixed[4]["issued"]
    check(reviewer["role"] == "architect" and fixed[4]["reply"]["brief"]["question"]
          and fixed[5] == dict(status="accepted", value="reviewed", request=reviewer["request"])
          and not fixed[6]["issued"] and not fixed[6]["reply"].get("alarm") and fixed[6]["remaining"] == 1,
          "Review missing or repeated")
    plan = [r for r in isolated if "at" in r]
    check([r["issued"] for r in plan] == [["left","right"],["architect"],[],[],["architect"],["late"],[]],
          "Unexpected grants")
    check(plan[4]["at"] < plan[1]["clock"][2] and plan[4]["states"][0]=="expired"
          and len({tuple(r["held"]["right"]) for r in plan}) == 1, "Late review or displaced peer")
    check(plan[-1]["deadlines"] == [90000,900000,393000] and plan[-1]["states"]==["stopped","active","active"]
          and plan[-1]["remaining"]==3 and isolated[-1]=={"status":"closed"}, "Changed replacement")
    check({tuple(i) for r in plan for i in r["held"].values()} ==
          {tuple(r["request"]) for r in isolated if r["status"] in ("accepted","retired")},
          "Unsettled request")
    initial = rows(root / "controls.jsonl")
    root = root / "final"
    controls = rows(root / "controls.jsonl")
    check(controls[0]["resource"] == load(root/"frozen.json")["settings"]["assembly"]["offer"], "Offer pin")
    cases = load(root / "cases.json")
    check(cases == load(root.parent / "cases.json") and len(cases)==23, "Different controls")
    check([c["label"] for c in cases] == [r["case"] for r in controls[1:]]
          == [r["case"] for r in initial[1:]], "Order")
    # Both groups contain a stop. Compare the ordered prefix before naming the suffix.
    archived = rows(earlier / "prepared.jsonl")[1:]
    check(len(archived)==14 and cases[:14]==load(earlier/"cases.json") and
          all(old["decision"] == new["decision"] for old,new in zip(archived,controls[1:15],strict=True)),
          "Changed previous decision")
    changed = [b["case"] for a,b in zip(initial[1:],controls[1:],strict=True) if a["decision"]!=b["decision"]]
    check(changed==["disabled"], "Unexpected change between corrected modules")
    edge = {r["case"]:r["decision"] for r in controls[15:]}
    for label in ("late-clock","no-calls","no-credits","disabled","stop"):
        check(not edge[label]["plan"]["credits"] and not edge[label].get("alarm"), label)
    check(edge["stop"]["brief"]["states"][-1]=="stopped", "Revived stopped task")
    check(edge["release"]["plan"]["credits"]==["architect"] and
          edge["sibling"]["plan"]["credits"]==["architect","right"], "Wrong recipients")
    redirect = edge["redirect"]["brief"]
    check(redirect["states"][-1]=="active" and
          redirect["save-due-ms"][-1] == redirect["save-clock"][1]+300000, "Reorientation lost")
    waiting = edge["external"]
    check(not waiting["plan"]["credits"] and waiting.get("alarm") and
          waiting["brief"]["save-clock"][1] == fixed[0]["at"], "Lost wake on external load")
    check(load(root/"bindings.json")==load(earlier/"bindings.json") and
          load(root/"frozen.json")["pairs"]==load(earlier/"frozen.json")["pairs"] and
          load(root/"frozen.json")["settings"]["limits"]==load(earlier/"frozen.json")["settings"]["limits"],
          "Changed task inputs or ceilings")
    return dict(preserved=len(archived), boundary_cases=len(edge), changed=changed,
                grants=[r["issued"] for r in plan], deadlines=plan[-1]["deadlines"],
                unused=plan[-1]["remaining"], checks="passed")


if __name__ == "__main__":
    print(json.dumps(audit(*map(Path,sys.argv[1:])), indent=2))
