"""Long-history OpenSession control with scripted replies and the local token counter."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
from unittest.mock import patch

from test_port import a, fixture, HERE, LIBRARY, SolveSession
from turn_control import collect, measure, open_scope, trace

RULE = "(define prioritize (feed:combine feed:unsuccessful feed:all))"
ROLES = ["writer", "peer"]
TASK = "Read the manifest and return the decision from the latest visible failing diagnostic."
PAD = " Log."*244


def answer(messages):
    if "Revise your evidence ranking" in messages[0]["content"]:
        brief = json.loads(messages[-1]["content"])
        assert brief["remaining"] == 2 and brief["missed"][0]["exit"] == 7
        return RULE
    assert messages[0]["content"] == "Return one decision."
    for msg in reversed(messages):
        if msg["content"].startswith("Decision "):
            assert any(m["content"] == "Manifest A." for m in messages)
            return msg["content"].split()[1]
    return "unknown"


def control(path):
    received = []

    def respond(messages):
        received.append(messages)
        return answer(messages)

    journal = a.solve.Journal(path)
    facts = dict(roster=dict(authors=["writer"], goals=["release"], done=[], repair=[]),
                 capacity=4, green=0, refutations=0, rejected=0, revisions=0, admitted=0,
                 truncated=0, seconds=0)
    started = time.monotonic()
    with (patch.dict(os.environ, OBS_VIEW_TRACE=str(path/"replay")),
          fixture(respond), a.solve.BridgeSessions(path) as sessions, sessions.issue(journal) as send):
        assert os.environ["OBS_FIXTURE_PORT"]
        ticket = open_scope(send)
        port = SolveSession(send, path, journal.event, ROLES, 3,
                            (HERE.parent/"deepswe/writer.lain").read_text(), LIBRARY, counted=True)

        def ask():
            port.order(ROLES, facts)
            assert list(port.pending) == ["writer"]
            uid = journal.event("writer", "model_request", lease=port.pending["writer"])
            info = port.start_turn("writer", uid, int(time.time()*1000)+120000,
                subject="release", limit=9000, pins=["signed"], feedback="observed",
                protocol="Return one decision.", before=[dict(role="user",content=TASK)],
                updates=[dict(role="user",content=f"Remaining {port.remaining}")])
            print("Turn", info.get("review"), info.get("ids"), info.get("tokens"), info.get("error"),
                  [(t["status"],t["cursor"],t.get("error")) for t in info.get("trials",[])], flush=True)
            assert info["status"]=="ready" and "error" not in info
            reply = collect(port, uid)["text"]
            journal.event("writer","receipt",request=uid,text=reply,author=info["author"])
            return info,reply

        def diagnosis(key, word, code):
            port.remember(key, "shell", "release", "Decision "+word+PAD, ROLES,
                          needs=["manifest"],exit_code=code)

        port.remember("signed", "public", "release", "Signature OK.", ROLES)
        port.remember("manifest", "tool", "release", "Manifest A.", ROLES)
        diagnosis("early","quarantine",7)
        for i in range(507):
            port.remember(f"log{i}", "shell", "release", f"Build {i}."+PAD, ROLES, exit_code=0)
        port.remember("private","refutation","release","Peer-only refutation.",["peer"])
        first,proposal = ask()
        assert first["author"] and first["observed"]==["early"] and proposal==RULE
        diagnosis("fresh","inspect",9)
        port.remember("latest", "shell", "release", "Packaged."+PAD, ROLES, exit_code=0)
        second,response = ask()
        assert response=="inspect" and second["review"]=="retain" and second["version"]==1
        assert second["ids"]==["signed","manifest","fresh"]
        failed = hashlib.sha256(response.encode()).hexdigest()
        refused = send("resume", ticket=ticket["ticket"], value=False, experiment=failed)
        repair, = refused["pending"]
        assert ticket["ticket"]!=repair["ticket"] and ticket["checkpoint"]==repair["checkpoint"]
        journal.event("writer","backjump",previous=ticket["ticket"],ticket=repair["ticket"])
        facts["refutations"] += 1
        port.retract("fresh")
        last,decision = ask()
        assert last["review"]=="covered" and last["version"]==1 and decision=="quarantine"
        assert last["ids"]==["signed","manifest","early"] and last["observed"]==["early"]
        assert not port.active and not port.pending and port.remaining==0
        assert send("known", ticket=repair["ticket"], experiment=failed)["known"]
        port.verify(send("resume",ticket=repair["ticket"],value=decision=="quarantine"))
        send("cancel")

    print("Elapsed through session close",time.monotonic()-started,flush=True)
    projections = [e["projection"] for e in map(json.loads,(path/"events.jsonl").read_text().splitlines())
                   if e["kind"]=="context"]
    captured = sorted((trace(f) for f in (path/"model-traces").glob("*/*.request.json.gz")),
                      key=lambda x:x["atMs"])
    assert len(received)==len(projections)==len(captured)==3
    for ms,packet,record in zip(received,projections,captured,strict=True):
        assert ms==record["request"]["messages"] and "Peer-only" not in str(ms)
        assert measure(record["request"])==packet["tokens"]<=808
    print("Verified three exact prompts including withdrawal and fresh support.")


if __name__=="__main__":
    if not __debug__ or os.environ.get("OBS_COUNTED_TURNS")!="1" or os.environ.get("OBS_INFERENCE_PORT"):
        raise RuntimeError("Enable assertions and OBS_COUNTED_TURNS with no external inference")
    root = Path(tempfile.mkdtemp(prefix="history-", dir=os.environ["OBS_ALLOCATION_DIR"]))
    print(root,flush=True)
    control(root)
