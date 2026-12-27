"""Private replay of audited supervision checks on the Observatory timeline."""
from pathlib import Path
import argparse

from audit_standby import inspect, load, ARM
from journal_replay import trace, ms, document
from observe_pilot import records, require
from supervised_transfer import client, SOURCE, LIMIT
from supervision_trace import annotate, snapshot


def recording(root, number, label, original=None):
    info = inspect(root, original)
    audit = info["checked"]
    program = original["program"] if original else SOURCE
    path = root / ARM
    view = trace(path, scripts=(client().initial, program), scripted=True)
    events = annotate(list(records(path / "events.jsonl")), view["events"])
    # The redacted live path must agree with the archived path on all
    # supervision decisions. Only the known local scripts can be shown.
    projected = snapshot(path)
    require(len(events) == len(projected))
    for raw, public in zip(events, projected, strict=True):
        require(all(raw.get(k) == public.get(k) for k in
                    ("k","r","t","supervision","drops","droppedBy")))
    for call in audit["turns"]:
        if call["live"]:
            e, = [e for e in events if e["k"] == call["terminal"] and
                  e["r"] == call["role"] and e["t"] == ms(call["end"])]
            e["provider"] = dict(start=ms(call["start"]), end=ms(call["settled"]),
                                 tokens=call["prompt"]+call["completion"])
    cost = audit["provider"]
    meta = dict(trigger=info["trigger"], grants=audit["grants"], planner=ms(audit["plannerDelay"]),
                worker=ms(audit["workerDelay"]),
                grant=ms(info["transfer"]["grant"]) if info.get("transfer") else None)
    return dict(view, pair=number, label=label, supervised=meta, fixture=not cost["calls"],
                calls=cost["calls"], used=cost["tokens"], outputLimit=LIMIT.output,
                wall=ms(cost["wall"]), passed=audit["verified"],
                proof=ms(audit["proof"]) if audit["proof"] is not None else None)


def render(arms):
    page = document(arms)
    script = Path(__file__).with_name("supervision_view.js").read_text()
    hooks = {
        "function header(){": script+"\nfunction header(){\n if(a.supervised)return supervisionHeader()",
        "function summary(){": "function summary(){\n if(a.supervised)return supervisionSummary()",
        "history(i);inspect(i)": "history(i);inspect(i);supervisionDetails(i)",
        "function explain(e){": """function explain(e){
 if(e.supervision?.reviewExpired)return 'The review reached its deadline. See the sampled team and the actual grants below.'
 if(e.drops)return 'A settled command was queued when the new team withdrew its role. The old payload was discarded.'
 if(e.k==='checked')return e.ok?'The independent repair checks passed.':'The independent checks rejected the patch.'""",
        "case 'checked':return e.ok?(": "case 'checked':return e.ok?(a.supervised||",
        "if(journalOnly()&&(a.reconsider||": "if(journalOnly()&&(a.supervised||a.reconsider||",
        "if(journalOnly()&&(a.competition||": """if(a.supervised){
   supervisionGraph(seen,node,level);connect();return
 }
 if(journalOnly()&&(a.competition||""",
        "if(data.arms.every(x=>x.authorReview)){": """selected=key(data.arms[0])
 root.querySelector('.foot').textContent='Local repair with a scripted opening and first rejection. Flash sessions use live model calls for the first consultation and up to two turns per replacement. No official grade. Only fixed Lain scripts are shown.'
 if(data.arms.every(x=>x.authorReview)){"""
    }
    for old,new in hooks.items():
        require(page.count(old) == 1)
        page = page.replace(old,new)
    return page


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--prior", type=Path, help="Original live session and queued-command controls")
    args = parser.parse_args()
    arms = [recording(args.session, 1, "Flash · Revised supervision")]
    if args.prior:
        saved = load(args.prior/"control.json")
        for i,(name, label) in enumerate([("live","Flash · Original supervision"),
                                        ("dry","Scripted · Before queue fix"),
                                        ("guarded","Scripted · After queue fix")], 2):
            arms.append(recording(args.prior/name, i, label, None if name=="guarded" else saved))
    args.output.write_text(render(arms))
