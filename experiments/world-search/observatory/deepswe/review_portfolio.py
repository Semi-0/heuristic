"""Run or audit the delayed-opening fixture through an installed portfolio."""
import argparse
from dataclasses import asdict, dataclass
import os
from pathlib import Path
from unittest.mock import patch

from meter import ObjectLimits, ReasoningLimits
from provider_control import Supply, exercise, health, save
import question_flash as fixture


@dataclass(frozen=True)
class Review:
    PROFILE: str
    LIMIT: ReasoningLimits
    goal = staticmethod(fixture.goal)
    participants = staticmethod(fixture.participants)

    def settings(self,agent):
        return dict(fixture.settings(agent),limits=asdict(self.LIMIT))

    def prepare(self,prior):
        with patch.object(fixture,"PROFILE",self.PROFILE):
            return fixture.prepare(prior)

    def local(self,prior,root):
        answer,agent = self.prepare(prior)
        def run(path,meter,deadline):
            fixture.require(meter.limits==self.LIMIT, "Changed provider capabilities")
            with patch.object(fixture,"PROFILE",self.PROFILE):
                return fixture.session(path,meter,deadline,answer=answer,agent=agent)
        root.mkdir(mode=0o700)
        fixture.worker.own_log(root)
        save(root/"settings.json",self.settings(agent))
        save(root/"before.json",health())
        store = Supply.create(root/"supply",self.LIMIT.slots)
        try:
            result = exercise(root,store,self.PROFILE,run,limits=self.LIMIT)
        finally:
            save(root/"after.json",health())
        save(root/"terminal.json",result)


def control(assembly, limits=ObjectLimits):
    return Review(assembly,limits(**asdict(fixture.LIMIT),minimum_output=256))


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assembly",required=True)
    parser.add_argument("prior",type=Path)
    parser.add_argument("--local-flash",type=Path,required=True)
    args=parser.parse_args()
    control(args.assembly).local(args.prior.resolve(),args.local_flash.resolve())
