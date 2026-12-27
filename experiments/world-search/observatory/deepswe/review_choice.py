"""Bind earlier paired outcomes and the archived Lain revision. No provider."""
import argparse
from hashlib import sha256
import os
from pathlib import Path

from audit_concurrent_feedback import audit as handoff
from audit_live_review import audit as paired
from concurrent_feedback import ARM, CASE, DIGEST, HERE, History, load, require, save
from solve_session import measurement_columns


def observations(study):
    evidence = paired(study/"flash")
    require(evidence == load(study/"audit.json"),"Changed paired measurements")
    pairs = [p for i,p in enumerate(evidence["trials"]) if i != CASE]
    require(len(pairs) == 4 and all(p["skip"]["case"] == p["during"]["case"] != CASE+1
            and p["skip"]["patch"] == p["during"]["patch"] for p in pairs),
            "Missing match or target information")
    columns = {}
    for key,arm in [("solo","skip"),("joint","during")]:
        column = [p[arm] for p in pairs]
        columns[key+"-pass"] = [int(x["verified"]) for x in column]
        columns[key+"-proof"] = [round(x["proof"]*1000) if x["verified"] else 0 for x in column]
        columns[key+"-wall"] = [round(x["wall"]*1000) for x in column]
    return measurement_columns(columns)


def source(prior, *, reuse=False):
    history = History(prior/"live"/ARM)
    change, = [e for e in history.events.values() if e["kind"] == "order" and e["role"] == "architect"]
    donor = change["source"]
    require(change["decision"]["status"] == "scheduled" and sha256(donor.encode()).hexdigest() == DIGEST,
            "Expected the approved author program")
    library = (HERE.parent/"review_choice.lain").read_text()
    rules = "" if reuse else (HERE/"compare_reviews.lain").read_text()
    select = '(experiment:route strategy:prior "invite")' if reuse else 'evidence:choose'
    fixture = (HERE/"review_handoff.lain").read_text()
    require(fixture.count("SAVED_PROGRAM") == fixture.count("CHOOSE") == 1, "Wrong template")
    return "\n".join([library,rules,fixture.replace("CHOOSE",select).replace("SAVED_PROGRAM",donor)])


def inputs(prior, recorded, study):
    require(handoff(recorded/"live",prior,live=True) == load(recorded/"live-audit.json"),
            "Live handoff audit mismatch")
    history = History(recorded/"live"/ARM)
    orders = [e for e in history.events.values() if e["kind"] == "order"]
    _,opening,first,joint = [e["decision"] for e in orders]
    require(first["resample"] and [r["role"] for r in joint["issued"]] == ["late","architect"],
            "Unexpected replay inputs")
    return dict(measurements=observations(study),source=source(prior),reuse=source(prior,reuse=True),
                opening=opening["observations"],first=first["observations"],failure=joint["observations"])


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prior","recorded","study","output"):
        parser.add_argument(name,type=Path)
    args = parser.parse_args()
    save(args.output,inputs(args.prior,args.recorded,args.study))
