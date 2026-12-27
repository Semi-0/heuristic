"""Interrupt an offline scripted portfolio with real outstanding workspace effects."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import threading
import time

from combined_control import Combined, Replies, HERE, LIMITS, message, TOOLS
from attempt import Unverified
from arm64 import IMAGE
from fixture import BASE, INIT, PROMPT
from workspaces import args, docker, require, retire_container


class Overlap(Replies):
    def __init__(self, mode, goal):
        super().__init__("left",goal)
        self.mode = mode
        self.pending = threading.Event()

    def adapter(self, port, work, meter, emit, base):
        self.work = work
        return super().adapter(port,work,meter,emit,base)

    def answer(self, body):
        ms = body["messages"]
        if ms[0]["role"]=="system":
            require(ms[1]["content"]==PROMPT, "Unexpected task")
            return message((HERE/"guarded.lain").read_text())
        require(ms[0]["content"]==PROMPT, "Unexpected worker task")
        role = ms[1]["content"]
        if role=="tool":
            require(self.pending.wait(10), "Expected concurrent inference")
            return message(json.dumps(dict(command=TOOLS["left"])))
        require(role=="late", "Unexpected grant")
        self.pending.set()
        require(self.tool.wait(30), "Tool did not start")
        if self.mode=="disconnect":
            return None
        require(self.verified.wait(30), "Missing timeout shutdown")
        return message("obsolete")

    def observe(self, role, kind):
        if role!="tool" or kind!="launched":
            return
        cid = self.work.ids[role]
        # Check the real child process, not merely the docker-exec client.
        docker("exec",cid,"bash","-ec", """
for n in {1..100}; do
    if test -f /tmp/peer-marker && test -f /app/decoy; then
        for f in /proc/[0-9]*/cmdline; do
            if test "$(tr '\\0' ' ' < "$f" 2>/dev/null || true)" = 'sleep 60 '; then exit 0; fi
        done
    fi
    sleep .02
done
exit 1""",timeout=5)
        require(not self.work.jobs[role].done() and self.owner.meter.status()["active"]==1,
                "No concurrent tool and inference")
        self.owner.record("overlap")
        if self.mode=="timeout":
            self.owner.shorten(time.monotonic()+.25)
        self.tool.set()


def exercise(root, mode):
    limits = {"tokens":replace(LIMITS,tokens=15000), "calls":replace(LIMITS,calls=1)}.get(mode,LIMITS)
    driver = Combined(case="race",logs_dir=root)
    driver.limits = limits
    driver.responses = lambda _,goal: Overlap(mode,goal)
    expected = {"timeout":TimeoutError,"disconnect":ConnectionError,
                "tokens":Unverified,"calls":Unverified}[mode]
    start = time.monotonic()
    cid = docker("run","--rm","--detach","--network=none","--pull=never",*args(8),
                 "--cap-drop=ALL","--security-opt=no-new-privileges","--label=lain.workspace=control",
                 "--entrypoint=/usr/bin/sleep",IMAGE,"180").decode().strip()
    try:
        docker("exec",cid,"bash","-ec",INIT)
        try:
            driver.run_portfolio(root,cid,dict(head=BASE,dirty=False),PROMPT)
        except expected as exc:
            stopped = time.monotonic()-start
            failure = type(exc).__name__
        else:
            raise ValueError("A stopped search returned successfully")
        require(docker("exec",cid,"bash","-ec",
                       "cd /app; test -z \"$(git status --porcelain)\"; git rev-parse HEAD"
                       ).decode().strip()==BASE, "Unverified collector changes")
    finally:
        retire_container(cid)
    row = dict(mode=mode, collector=cid, stopped=stopped, exception=failure,
               total=time.monotonic()-start, retired=True)
    (root/"result.json").write_text(json.dumps(row)+"\n")
    return row


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("mode",choices=("timeout","disconnect","tokens","calls"))
    opt = parser.parse_args()
    path = Path(tempfile.mkdtemp(prefix=opt.mode+"-",dir=opt.out.resolve(strict=True)))
    print(path,flush=True)
    print(exercise(path,opt.mode))
