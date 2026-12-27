"""Audit grant eligibility on original clocks, without predicting solve times."""
import json
from pathlib import Path
import sys


def require(condition):
    if not condition:
        raise ValueError("Unexpected review or changed worker offer")


def audit(path, label, rows):
    with (path / "events.jsonl").open() as f:
        events = list(map(json.loads, f))
    orders = [e for e in events if e["kind"] == "order"]
    first = next(e for e in events if e["kind"] == "output")
    ready = orders[2]["decision"]
    b = ready["observations"]
    old = ready["offer"]
    now = b["clock"]["elapsed-ms"]
    due = b["measurements"]["save-clock"][2]
    ages = b["clock"]["workers"]
    who, = old["credits"]
    require(who == first["role"] and "last-tool-ms" in ages[who])
    require(now < due and "architect" not in old["team"])
    require(next(e["seconds"] for e in events if e["kind"]=="evidence" and
                 e.get("category")=="dispatch-result") <= (now+1)/1000)
    local = {k[len(label)+1:]:v for k,v in rows.items() if k.startswith(label+"-")}
    require(set(local)=={"2","5","7","slots","turns","calls","spare","disabled",
                         "no-return","paused","reviewed","timer"})
    for key,order in zip(("2","5"),orders[:2]):
        d = order["decision"]
        require(local[key]["plan"] == d["offer"])
        require(local[key].get("outputs") == d.get("outputs"))
    deadlines = ready["brief"]["save-due-ms"]
    for key, entry in local.items():
        if key in ("2","5"):
            continue
        brief,plan = entry["brief"],entry["plan"]
        require(brief["save-due-ms"] == deadlines)
        require(plan.get("feedback-first") and entry["alarm"] and entry["await-idle"])
        require(brief["plan-readers"] == ["architect"])
        selected = key in ("7","spare","timer")
        active = [] if key=="paused" else [who]
        require(plan["credits"] == (["architect"] if selected else []) + active)
        require([r for r in plan["team"] if r!="architect"] ==
                [r for r in old["team"] if key!="paused" or r!=who])
        if selected:
            require(entry["outputs"] == [dict(role="architect",tokens=1536,thinking=1024,
                                              **{"json-object":True})])
            t = now if key!="timer" else due
            require(brief["save-clock"] == [1,t,due+60000,t+120000])
            require(0 < len(brief["question"]) <= 160)
            require(plan["wake-ms"]==120000)
        else:
            require("question" not in brief and "outputs" not in entry)
            expected = due+60000 if key=="reviewed" else due
            require(brief["save-clock"][2] == expected)
            require(plan["wake-ms"] == expected-now)
    review = next(e for e in orders if "architect" in e["decision"].get("offer",{}).get("credits",[])
                  and "question" in e["decision"].get("brief",{}))
    old_sample = review["decision"]["observations"]["clock"]["elapsed-ms"]
    return dict(first_output_ms=round(first["seconds"]*1000), worker=who,
                prior_check_ms=due, prior_review_sample_ms=old_sample,
                eligible_sample_ms=now, lead_to_timer_ms=due-now,
                lead_to_prior_sample_ms=old_sample-now,
                jobs_still_in_tools=[r for r,c in ages.items() if "tool-ms" in c],
                original_credits=old["credits"], replay_credits=local["7"]["plan"]["credits"],
                deadlines_ms=deadlines, next_check_ms=due+60000)


if __name__ == "__main__":
    root,early,dual = map(Path,sys.argv[1:])
    receipt = json.loads((root / "watchdog.json").read_bytes())
    require(receipt["token"] in (root/"decisions.log").read_text().splitlines()[0]
            and receipt["exit"]==0 and receipt["finished"]
            and not receipt["interrupted"] and not receipt["signals"])
    with (root/"results.jsonl").open() as f:
        records = list(map(json.loads,f))
    results = {r["case"]:r for r in records}
    require(len(records)==len(results)==24)
    summary = {k:audit(path,k,results) for k,path in [("one",early),("two",dual)]}
    print(json.dumps(summary,indent=2))
