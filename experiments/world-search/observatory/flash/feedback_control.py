"""Exercise the feedback port on a scripted release review. No benchmark or live model."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import threading
import time
from unittest.mock import patch

from test_port import a, fixture, HERE, LIBRARY, SolveSession
from turn_control import deadline, measure, open_scope, trace
from view_control import RULE

ROLES = ["writer", "peer"]
TASK = "Review the package. Report the latest decision visible to you."
PRIVATE = "Independent signature service"
PROMPT = dict(before=[dict(role="user", content=TASK)], subject="release", limit=9000, pins=["signed"])


def answer(messages):
    if messages[0]["content"] == PRIVATE:
        return "confirmed"
    if "Revise your evidence ranking" in messages[-1]["content"]:
        brief = json.loads(messages[-1]["content"])
        assert [x["kind"] for x in brief["missed"]] == ["constraint"]
        return RULE
    for msg in reversed(messages):
        if msg["content"].startswith("Decision "):
            return msg["content"].split()[1]
    return "publish"


def control(path, sessions, adaptive, received, peer, release):
    journal = a.solve.Journal(path)
    source = (HERE / "pair.lain").read_text()
    facts = dict(roster=dict(authors=ROLES, goals=["release", "signature"], done=[], repair=[]),
                 capacity=4, green=0, refutations=0, rejected=0, revisions=0, admitted=0,
                 truncated=0, seconds=0)
    with sessions.issue(journal) as send:
        ticket = open_scope(send)
        port = SolveSession(send, path, journal.event, ROLES, 6, source, LIBRARY, counted=True)

        def add(i, word):
            port.remember(f"rule{i}", "constraint", "release", "Decision "+word+" Log."*244,
                          ["writer"], needs=["index"])
            port.remember(f"log{i}", "tool", "release", "Latest build output."+" Log."*244,
                          ["writer"])

        def dispatch(target, with_peer=False):
            ready = ROLES if with_peer else ["writer"]
            order = port.order(ready, facts)
            assert set(port.pending) == set(ready), order
            if with_peer:
                uid = journal.event("peer", "model_request", lease=port.pending["peer"])
                info = port.start_turn("peer", uid, deadline(), before=[dict(role="user", content=PRIVATE)],
                                       subject="release", limit=9000, feedback=["signed"])
                assert info["status"] == "ready" and info["ids"] == ["signed", "private"]
                assert peer.wait(10)
            uid = journal.event("writer", "model_request", lease=port.pending["writer"])
            info = port.start_turn("writer", uid, deadline(), **PROMPT, feedback=[target] if adaptive else None,
                                   prepare=with_peer)
            if with_peer:
                assert info["status"] == "preparing" and uid not in port.active
                release.set()
            until = time.monotonic()+25
            rows = {}
            while (port.active or port.preparing) and time.monotonic() < until:
                inbox = port.poll()
                for row in inbox["ready"]:
                    assert row["status"] == "accepted"
                    role = row["lease"][1]
                    rows[role] = row
                    journal.event(role, "receipt", request=row["id"], text=row["result"]["text"],
                                  author=row.get("author", False), queue_ns=row["queue-ns"])
                    if role == "peer":
                        port.remember("late", "tool", "release", "Late independent confirmation.", ["peer"])
                if uid in inbox.get("prepared", []):
                    info = port.commit_turn(uid)
                    assert info["background"]
                    try:
                        port.commit_turn(uid)
                    except ValueError:
                        pass
                    else:
                        raise AssertionError("Replayed a prepared turn")
                if port.active or port.preparing:
                    time.sleep(.01)
            assert info["status"] == "ready" and "signed" in info["ids"] and "private" not in info["ids"]
            assert set(rows) == set(ready)
            if with_peer:
                assert rows["peer"]["result"]["text"] == "confirmed"
            result = rows["writer"]
            assert result.get("author", False) == info.get("author", False)
            print("Turn", info.get("review"), info["version"], info["ids"], info["tokens"],
                  [(t["phase"], t["status"]) for t in info.get("trials", [])], flush=True)
            return info, result["result"]["text"]

        port.remember("signed", "public", "release", "Signature OK.", ROLES)
        port.remember("private", "tool", "release", "Peer-only audit reference.", ["peer"])
        port.remember("index", "tool", "release", "Manifest records.", ["writer"])
        first, premature = dispatch("signed")
        assert first["path"] == "whole" and premature == "publish"
        failed = hashlib.sha256(premature.encode()).hexdigest()
        refused = send("resume", ticket=ticket["ticket"], value=False, experiment=failed)
        repair, = refused["pending"]
        assert ticket["ticket"] != repair["ticket"] and ticket["checkpoint"] == repair["checkpoint"]
        journal.event("writer", "backjump", previous=ticket["ticket"], ticket=repair["ticket"])
        facts["refutations"] += 1
        add(1, "quarantine")
        _, response = dispatch("rule1")
        assert response == (RULE if adaptive else "publish")
        add(2, "inspect")
        _, response = dispatch("rule2", with_peer=True)
        assert response == ("inspect" if adaptive else "publish")
        add(3, "rebuild")
        _, response = dispatch("rule3")
        assert response == ("rebuild" if adaptive else "publish")
        port.remember("failed", "refutation", "release", "Decision suspend"+" Check."*244, ["writer"])
        port.remember("obsolete", "constraint", "release", "Decision retry"+" Log."*244,
                      ["writer"], needs=["index"])
        last, decision = dispatch("failed")
        assert decision == "suspend" and last["ids"] == ["signed", "index", "failed"]
        assert not port.active and not port.pending and not port.preparing and port.remaining == 0
        assert send("known", ticket=repair["ticket"], experiment=failed)["known"]
        port.verify(send("resume", ticket=repair["ticket"], value=decision == "suspend"))
        send("cancel")

    projections = [e["projection"] for e in map(json.loads,(path/"events.jsonl").read_text().splitlines())
                   if e["kind"] == "context"]
    captured = sorted((trace(f) for f in (path/"model-traces").glob("*/*.request.json.gz")),
                      key=lambda x:x["atMs"])
    assert len(received) == len(projections) == len(captured) == 6
    for ms, packet, record in zip(received, projections, captured, strict=True):
        assert ms == record["request"]["messages"]
        assert measure(record["request"]) == packet["tokens"]
        assert ("Peer-only" in str(ms)) == (ms[0]["content"] == PRIVATE)
    if adaptive:
        assert [p["review"] for p in projections] == ["covered","revise","covered","retain","covered","restore"]
        assert [p["version"] for p in projections] == [0,0,0,1,1,2]
    print("Verified",len(captured),"requests",flush=True)


def exercise(root, adaptive):
    path = root / ("adaptive" if adaptive else "fixed")
    path.mkdir()
    received = []
    peer = threading.Event()
    release = threading.Event()

    def respond(messages):
        received.append(messages)
        if messages[0]["content"] == PRIVATE:
            peer.set()
            assert release.wait(25)
        return answer(messages)

    with (patch.dict(os.environ, OBS_VIEW_TRACE=str(path/"replay")),
          fixture(respond), a.solve.BridgeSessions(path) as sessions):
        assert os.environ["OBS_FIXTURE_PORT"]
        control(path, sessions, adaptive, received, peer, release)


if __name__ == "__main__":
    if not __debug__ or os.environ.get("OBS_COUNTED_TURNS") != "1":
        raise RuntimeError("Enable assertions and OBS_COUNTED_TURNS")
    root = Path(tempfile.mkdtemp(prefix="review-", dir=os.environ["OBS_ALLOCATION_DIR"]))
    print(root, flush=True)
    exercise(root, True)
    exercise(root, False)
