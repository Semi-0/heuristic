"""One opt-in local repair. Keep the saved launch and 150 s delivery unchanged."""
import argparse
from dataclasses import asdict
from functools import partial
import os
from pathlib import Path
from unittest.mock import patch

from meter import ReasoningLimits
from provider_control import Supply, exercise, health, save
import question_flash as prior
from question_flash import goal, participants, require

PROFILE = "deliberation"
LIMIT = ReasoningLimits(**asdict(prior.LIMIT),minimum_output=256)


def settings(agent):
    return dict(prior.settings(agent),limits=asdict(LIMIT))


def prepare(root):
    with patch.object(prior, "PROFILE", PROFILE):
        return prior.prepare(root)


def session(path, meter, deadline, *, answer, agent):
    require(meter.limits==LIMIT, "Wrong provider capabilities")
    with patch.object(prior, "PROFILE", PROFILE):
        return prior.session(path,meter,deadline,answer=answer,agent=agent)


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prior",type=Path)
    parser.add_argument("--local-flash",required=True,type=Path)
    args = parser.parse_args()
    answer, agent = prepare(args.prior.resolve())
    root = args.local_flash.resolve()
    root.mkdir(mode=0o700)
    prior.worker.own_log(root)
    save(root/"settings.json",settings(agent))
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMIT.slots)
    try:
        result = exercise(root,store,PROFILE,partial(session,answer=answer,agent=agent),limits=LIMIT)
    finally:
        save(root/"after.json",health())
    save(root/"terminal.json",result)
