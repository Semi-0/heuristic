"""Export finished pilot arms to a self-contained redacted replay, without a server."""
import argparse
import json
import os
from pathlib import Path

from meter import decode_limits
from observe_pilot import HERE, snapshot, require, read, ms
from pilot_metrics import journal, reservations


def render(pilot):
    # Rebuild from the observer's projection. Never embed raw messages,
    # commands, model traces, task text or a separate live site's payload.
    data = snapshot(pilot)
    arms = data["arms"]
    require(arms and all(a["events"] and a["events"][-1]["k"]=="terminal" for a in arms))
    limits = decode_limits(read(pilot/"frozen.json")["settings"]["limits"])
    for arm in arms:
        attempt = pilot/f"{arm['pair']:02}"/arm["client"]/"attempt"
        if (attempt/"meter.jsonl").exists():
            balance = read(attempt/"balance.json")
            require(isinstance(balance,dict))
            usage,_ = reservations(journal(attempt/"meter.jsonl"),limits,balance)
            require(usage["calls"]==arm["calls"] and usage["tokens"]==arm["used"]
                    and usage["peak"]==arm["peak"] and ms(usage["union"])<=arm["wall"])
            arm["reservations"] = dict(busy=ms(usage["union"]),overlap=ms(usage["overlap"]),
                                       peak=usage["peak"],slots=usage["slots"])
    payload = json.dumps(dict(arms=arms, comparisons=data["comparisons"]),separators=(",",":"),
                         allow_nan=False).replace("<",r"\u003c")
    return ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
            '<title>Recorded DeepSWE assignments · Lain Observatory</title>'
            '<style>body{margin:0}button,select{font:inherit}</style><body>'
            '<script id="ds-recorded" type="application/json">'+payload+'</script>'
            + (HERE/"pilot_view.html").read_text() + '</body>')


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pilot",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    html = render(args.pilot)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(html)
