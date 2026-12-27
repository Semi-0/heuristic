"""Exercise an observer upgrade on disposable copies of a closed private replay."""
import json
from pathlib import Path
import shutil
import sys
import tempfile

import observe_pilot as observer


def files(site):
    return [(site/("index."+ext)).read_bytes() for ext in ("html","json")]


def check(pilot, before, output):
    base=pilot/"observer/base"
    old=files(before)
    old_feed=json.loads(old[1])
    prior=old_feed["deepswe"]
    assert prior==json.loads(
        (pilot/"observer/ddb-terminal.json").read_bytes())
    with tempfile.TemporaryDirectory() as work:
        root=Path(work)
        site=root/"copy"
        site.mkdir()
        def restore():
            for ext,raw in zip(("html","json"),old):
                (site/("index."+ext)).write_bytes(raw)
        def reject(predecessor):
            original=files(site)
            try:
                observer.watch(pilot,base,site,predecessor=predecessor)
            except ValueError:
                assert files(site)==original
            else:
                raise AssertionError("Accepted mismatched predecessor")

        restore()
        reject(None)
        for ext,raw in zip(("html","json"),old):
            (site/("index."+ext)).write_bytes(raw+b" ")
            reject(before)
            restore()
        active=prior["arms"][0]
        active["status"]="running"
        (site/"index.json").write_text(json.dumps(old_feed))
        other=root/"open"
        shutil.copytree(site,other)
        reject(other)
        restore()
        observer.watch(pilot,base,site,predecessor=before)
        upgraded=files(site)
        assert upgraded[0]==observer.page((base/"index.html").read_text()).encode()
        old_feed=json.loads(old[1])
        new_feed=json.loads(upgraded[1])
        prior=old_feed.pop("deepswe")
        updated=new_feed.pop("deepswe")
        assert old_feed==new_feed==json.loads((base/"index.json").read_bytes())
        assert prior["comparisons"]==updated["comparisons"]
        previous,=prior["arms"]
        current,=updated["arms"]
        assert current["status"]==previous["status"]=="timeout"
        assert current["events"]==previous["events"]
        assert current["accounting"]["state"]=="outstanding"
        # Continue an already upgraded page with the usual watcher guard.
        observer.watch(pilot,base,site)
        assert files(site)[0]==upgraded[0]
        output.mkdir(mode=0o700)
        for ext,raw in zip(("html","json"),upgraded):
            (output/("index."+ext)).write_bytes(raw)
    assert files(before)==old
    print(len(current["events"]),"events unchanged. Same comparisons and archives.")
    print("Default mismatch, changed HTML, changed data and live predecessor refused without writes.")


if __name__=="__main__":
    check(*map(Path,sys.argv[1:]))
