"""Add timing to trusted private replays. Only the measured phase can be new data."""
import json
from pathlib import Path
import sys

from observe_pilot import project, records, require
from stage_feedback_timing import instrument


def render(page, journals):
    head, begin, tail = page.read_text().partition('<script id="ds-offline" type="application/json">')
    text, end, tail = tail.partition('</script>')
    require(begin and end)
    original = json.loads(text)
    for arm, path in zip(original["arms"], journals, strict=True):
        rows = list(records(path / "events.jsonl"))
        for e in rows:
            if "total_tokens" not in (e.get("usage") or {}):
                e.pop("usage", None)
        projected = project(rows, 0)
        for event, checked in zip(arm["events"], projected, strict=True):
            for key in ("k", "r", "t", "link", "evidence", "readers", "dispatchResult",
                        "refutedBy", "peerNote", "request", "cost"):
                require(event.get(key) == checked.get(key))
            if "offerMs" in checked:
                require(event.get("offerMs", checked["offerMs"]) == checked["offerMs"])
                event["offerMs"] = checked["offerMs"]
            else:
                require("offerMs" not in event)
        print(path.name, len(projected), "events", sum("offerMs" in e for e in projected), "offer timings")
    payload = json.dumps(original, separators=(",", ":")).replace("<", r"\u003c")
    return instrument(head + begin + payload + end + tail, Path(__file__).resolve().parent)


if __name__ == "__main__":
    page, destination, *journals = map(Path, sys.argv[1:])
    result = render(page, journals)
    with destination.open("x") as f:
        f.write(result)
