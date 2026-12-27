"""Offline solve controls. All model messages go to a local fixture."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import threading
import time
from unittest.mock import patch

import pilot_projects as a
from solve_session import SolveSession

HERE = Path(__file__).parent
ROOT = Path(os.environ["OBS_ALLOCATION_DIR"])
LIBRARY = "\n".join((HERE/f).read_text() for f in ("width.lain", "portfolio.lain"))


@contextmanager
def fixture(answer):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            assert self.path == "/v1/chat/completions"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert body["stream"] is True and body["temperature"] == 1 and body["max_tokens"] == 8192
            assert body["chat_template_kwargs"] == dict(enable_thinking=True, reasoning_effort="xhigh")
            assert self.headers["X-Request-Id"]
            reply = answer(body["messages"])
            text, finish = reply if isinstance(reply, tuple) else (reply, "stop")
            event = dict(choices=[dict(delta=dict(content=text), finish_reason=finish)],
                         usage=dict(completion_tokens=1))
            self.send_response(200)
            self.send_header("Content-Type","text/event-stream")
            self.end_headers()
            self.wfile.write(("data: "+json.dumps(event)+"\n\ndata: [DONE]\n\n").encode())

    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            with patch.dict(os.environ, OBS_FIXTURE_PORT=str(server.server_port), LAIN_FLASH_PROJECTS="1"):
                yield
        finally:
            server.shutdown()
            t.join()


def check_port():
    path = ROOT / "port"
    path.mkdir(parents=True)
    release = threading.Event()
    entered = threading.Event()
    def answer(messages):
        if messages[0]["content"] == "construct":
            entered.set()
            assert release.wait(90)
        return "example"

    with fixture(answer), a.solve.BridgeSessions(path) as sessions:
        journal = a.solve.Journal(path)
        with sessions.issue(journal) as send:
            state = send("seek", capacity=4, reserve=0)
            print("Seek", state["limits"]["agents"])
            ticket = next(r["ticket"] for r in state["pending"] if r["role"] == "reproduce")
            state = send("resume", ticket=ticket, value=True)
            roles = ["construct", "integrate", "examples", "boundaries", "reference"]
            port = SolveSession(send, path, journal.event, roles, 6, (HERE/"pair.lain").read_text(), LIBRARY)
            facts = dict(roster=dict(authors=roles, goals=["project"]*5, repair=[], done=[]),
                         rejected=0, admitted=0, seconds=0, green=0, refutations=0, truncated=0)

            def order(source=None, ready=roles):
                result = port.order(ready, facts, source=source, author="construct" if source else None)
                print("Order",result["status"],port.pending,result.get("error"),result.get("reused"))
                return result

            def dispatch():
                for role in list(port.pending):
                    mid = journal.event(role,"model_request",lease=port.pending[role])
                    port.start(role, mid, [dict(role="user",content=role)], int(time.time()*1000)+100000)

            def collect(n):
                started = time.monotonic()
                batch = []
                while len(batch)<n and time.monotonic()-started < 10:
                    batch.extend(port.poll()["ready"])
                    time.sleep(.02)
                assert len(batch)==n, batch
                return batch

            assert order()["idle"] == 2 and list(port.pending)==roles[:2]
            dispatch()
            assert entered.wait(5)
            first, = collect(1)
            assert first["lease"][1]=="integrate" and first["result"]["text"]=="example"
            try:
                port.start("integrate","stale",[],0)
                raise AssertionError("Reused grant")
            except KeyError:
                pass
            facts.update(accepted=1)
            assert order('(define accepted 0)')["status"]=="invalid" and port.remaining==4
            facts["refutations"]=1
            r = order((HERE/"expand.lain").read_text())
            assert list(port.pending)==roles[1:4] and not r["cancel"]
            dispatch()
            got = collect(3)
            assert all(d["status"]=="accepted" for d in got)
            changed = (HERE/"pair.lain").read_text().replace("(portfolio:width b 2 30000)",
                       '(portfolio:grant b (data:vector "reference") 30000)')
            r = order(changed)
            assert r["cancel"]==[port.active[next(iter(port.active))]] and port.remaining==0
            dispatch()
            assert collect(1)[0]["lease"][1]=="reference"
            release.set()
            late, = collect(1)
            assert late["status"]=="retired" and "result" not in late
            assert order()["status"]=="exhausted"
            ticket, = state["pending"]
            state = send("resume",ticket=ticket["ticket"],value=True)
            port.verify(state)
            assert port.closed and state["support"]==2
            send("cancel")
            print("Verified",state["verification"])
    print("Port control passed. No provider calls.")


def same_driver():
    path = ROOT / "interchange"
    path.mkdir(parents=True)
    spec = a.protocol([4])[0]
    assert spec["project"]=="aplenty"
    def answer(messages):
        if messages[0]["content"]==a.AUTHOR_PROMPT:
            return (HERE/"pair.lain").read_text().replace("b 2 30000",
                     "b (if (< 0 (data:get b :refutations)) 3 2) 30000")
        assert messages[0]["content"]==a.OS_PROMPT
        if "All four public groups passed" in messages[-1]["content"]:
            return "ready"
        mark = "repaired" if "repair failures" in messages[-1]["content"] else "failed"
        return json.dumps(dict(command=f'echo "# {mark}" >> scheduler/syntax.py'))

    def probe(files, cases, key):
        good = "# repaired" in files["scheduler/syntax.py"]
        return dict(ok=good, passed=int(good), total=1)

    with fixture(answer), a.solve.BridgeSessions(path) as sessions, \
         patch.object(a, "check", probe):
        for name in ("pair","expand","authored"):
            source = (HERE / (name+".lain")).read_text()
            task = dict(spec, arm=name)
            row = a.assignment(path,sessions,task,strategy=source,turns=24)
            folder = path / (spec["block"]+"-"+name)
            events = [json.loads(e) for e in (folder/"events.jsonl").read_text().splitlines()]
            ledger = [json.loads(e) for e in (folder/"leases.jsonl").read_text().splitlines()]
            print(name,{k:row[k] for k in ("requests","seconds","backjumps","revisions","workers","delivered")})
            assert row["delivered"] and row["backjumps"]==1
            assert row["remaining"]+sum(e["kind"]=="model_request" for e in events)==24
            assert row["peakOutstanding"]<=4 and row["revisions"]==int(name=="authored")
            assert ledger[-1]["action"]=="verified" and ledger[-1]["premise-count"]==2
            assert any(e["kind"]=="order" and e["decision"].get("resample") for e in events)
            assert len(row["workers"])=={"pair":2,"expand":4,"authored":3}[name]
            assert any(e["kind"]=="feedback" and "repair failures" in e["text"] for e in events)
            assert any(e["kind"]=="ready" for e in events)
            assert row["authorRequests"]==int(name=="authored")
    print("Three strategies shared one driver, offline verifier and budget.")


if __name__ == "__main__":
    import sys
    if "driver" not in sys.argv:
        check_port()
    same_driver()
