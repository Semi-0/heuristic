"""Build a self-contained replay from the local, audited paired controls."""
import argparse
import json
from pathlib import Path

from audit_alongside import audit
from observe_pilot import project, records

LABELS = {
    "inspect+revise":"Slow private tool · Combined",
    "inspect":"Slow private tool · Separate",
    "share+revise":"Shared output · Combined",
    "share":"Shared output · Separate",
    "invalid":"Rejected plan with command",
    "invalid-only":"Rejected plan alone",
    "self":"Request the busy worker",
}


def recording(folder, case, summary, *, label=None):
    journal = list(records(folder/case/"events.jsonl"))
    # The fixture counts JSON characters. Its mock usage has no provider totals.
    for event in journal:
        event.pop("usage", None)
    events = project(journal, 0)
    # Only the audited scripts may embed source in a local replay. The live
    # projector never receives an option to include arbitrary model text.
    sources = (r["source"] for r in journal if r["kind"] == "order")
    orders = (r for r in events if r["k"] == "order")
    for row, source in zip(orders, sources, strict=True):
        if source is not None:
            row["source"] = source
    return dict(client="ddb", label=label if label is not None else LABELS[case], events=events, calls=summary["calls"],
                proof=round(1000*summary["proof"]), wall=round(1000*summary["wall"]),
                cost=round(1000*summary["policy"]))


def render(folder):
    results = audit(folder)
    arms = [dict(pair=i,**recording(folder, case, results[case]))
            for i,case in enumerate(LABELS,1)]
    return document(arms)


def document(arms):
    """Render already audited, private scripted controls with the same graph as the feed."""
    payload = json.dumps(dict(arms=arms), separators=(",",":")).replace("<",r"\u003c")
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Commands and policy decisions · Lain Observatory</title>'
            '<style>body{margin:0}button,select{font:inherit}</style><body>'
            '<script id="ds-offline" type="application/json">'+payload+'</script>'
            + Path(__file__).with_name("pilot_view.html").read_text() + '</body>')


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_text(render(args.folder))
