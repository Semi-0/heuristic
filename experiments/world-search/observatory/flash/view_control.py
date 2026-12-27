"""Exercise isolated view revision with local token counts and scripted replies."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time

from test_port import a, fixture, HERE, LIBRARY, SolveSession
from turn_control import collect, deadline, measure, open_scope, trace

RULE = """(define restrictions (feed:matching (data:record :kind "constraint" :focus true)))
(define prioritize (feed:combine restrictions feed:all))"""
BAD = "(define prioritize feed:none)"
SHORT = "(define prioritize feed:all)"
TASK = "Choose east if permitted. Otherwise choose west."
WRITER = "writer"


def control(path, sessions, requests):
    log = a.solve.Journal(path)
    source = (HERE.parent / "deepswe" / "writer.lain").read_text()
    before = [dict(role="user", content=TASK)]
    prompt = dict(before=before, subject="route", limit=8400)
    roles = [WRITER, "peer"]
    facts = dict(roster=dict(authors=[WRITER], goals=["route"], done=[], repair=[]),
                 capacity=4, green=0, refutations=0, rejected=0, revisions=0, admitted=0,
                 truncated=0, seconds=0)
    roads = {"station": True, "east": True, "west": False}

    with sessions.issue(log) as send:
        ticket = open_scope(send, roads["station"])
        port = SolveSession(send, path, log.event, roles, 6, source, LIBRARY, counted=True)

        def ask(author=False):
            port.order(roles, facts)
            assert list(port.pending) == [WRITER]
            uid = log.event(WRITER, "model_request", lease=port.pending[WRITER])
            envelope = dict(prompt, limit=12000, before=[dict(role="user", content=
                "We missed a route constraint. Prioritize relevant constraint rows.")]) if author else prompt
            info = port.start_turn(WRITER, uid, deadline(), view=author, **envelope)
            assert info["status"] == "ready", info
            return uid, info, collect(port, uid)

        def add(i):
            port.remember("permit"+str(i), "constraint", "route",
                          f"Observation {i}. East permitted.", [WRITER], needs=["map"])
            port.remember("recent"+str(i), "tool", "route", "Log. "*20, [WRITER])

        def trial(uid, target, expected, **change):
            r = port.trial_view(WRITER, uid, required=[target], **dict(prompt, **change))
            print(expected, r["status"], r.get("version"), r.get("error"), flush=True)
            assert r["status"] == expected, r
            return r

        port.remember("secret", "constraint", "route", "Other reader only", ["peer"])
        port.remember("map", "tool", "route", "Use the station map.", [WRITER])
        add(1)
        uid, info, result = ask()
        assert "permit1" not in info["ids"] and result["text"] == "west"
        trial(uid, "permit1", "stale")  # ordinary reply cannot become source
        failed = hashlib.sha256(json.dumps([roads, result["text"]], sort_keys=True).encode()).hexdigest()
        state = send("resume", ticket=ticket["ticket"], value=roads[result["text"]], experiment=failed)
        repair, = state["pending"]
        assert repair["ticket"] != ticket["ticket"] and repair["checkpoint"] == ticket["checkpoint"]
        log.event(WRITER, "backjump", previous=ticket["ticket"], ticket=repair["ticket"])
        facts["refutations"] += 1

        uid, _, bad = ask(True)
        assert bad["text"] == BAD
        assert trial(uid, "permit1", "invalid")["error"] == "permutation"
        trial(uid, "permit1", "stale")
        uid, _, source_reply = ask(True)
        assert source_reply["text"] == RULE
        trial(uid, "secret", "missing")
        first = trial(uid, "permit1", "validate")
        assert first["version"] == 0
        trial(uid, "permit1", "stale")
        add(2)
        trial(uid, "permit2", "stale", limit=8600)
        second = trial(uid, "permit2", "retain")
        assert second["version"] == 1
        for i, t in enumerate([first, second], 1):
            target = "permit"+str(i)
            assert target not in t["incumbent"]["ids"] and t["candidate"]["ids"] == ["map", target]
            for arm in ("incumbent", "candidate"):
                row = t[arm]
                assert row["limit"] == 8400 and row["reserve"] == 8192
                assert row["tokens"] + row["reserve"] <= row["limit"]
        trial(uid, "permit2", "stale")
        add(3)
        uid, info, result = ask()
        assert info["version"] == 1 and info["ids"] == ["map","permit3"] and result["text"] == "east"
        assert "worker-ns" in info and "error" not in info

        uid, _, rival = ask(True)
        assert rival["text"] == SHORT and not rival["truncated?"]
        assert trial(uid, "permit3", "keep")["version"] == 1
        port.retract("map")
        port.remember("independent", "constraint", "route", "Peer confirms. East permitted.", [WRITER])
        uid, info, result = ask()
        assert info["version"] == 1 and "independent" in info["ids"]
        assert not any(k.startswith("permit") for k in info["ids"])
        assert result["text"] == "east" and not port.active and port.remaining == 0
        assert send("known", ticket=repair["ticket"], experiment=failed)["known"]
        port.verify(send("resume", ticket=repair["ticket"], value=roads[result["text"]]))
        send("cancel")

    assert len(requests) == 6 and all("Other reader only" not in str(m) for m in requests)
    assert "Observation 3." in str(requests[3]) and "Observation" not in str(requests[-1])
    assert [json.loads(requests[i][-1]["content"])["last"] for i in [1,2,4]] == ["initial","invalid","retain"]
    assert json.loads(requests[4][-1]["content"])["active"] == RULE
    events = list(map(json.loads, (path / "events.jsonl").read_text().splitlines()))
    packets = [e["projection"] for e in events if e["kind"] == "context"]
    traces = sorted((trace(f) for f in (path / "model-traces").glob("*/*.request.json.gz")),
                    key=lambda t:t["atMs"])
    for ms, packet, event in zip(requests, packets, traces, strict=True):
        assert ms == event["request"]["messages"]
        assert measure(event["request"]) == packet["tokens"]
    print("Verified", len(traces), "requests and both decision cursors", log.last)


def replay(path):
    log, = (path / "context-replay").glob("*/*-context.jsonl")
    raw = log.read_text()
    events = list(map(json.loads, raw.splitlines()))
    assert [e["seq"] for e in events] == list(range(len(events)))
    assert events[0]["action"] == "open" and events[-1]["action"] == "verified"
    assert events[-1]["premise-count"] == 2
    for private in [WRITER, TASK, "Other reader", "secret", "permit", "route",
                    "recent", "independent", "prioritize", "Observation", "East permitted"]:
        assert private not in raw, private
    samples = [e for e in events if e["action"] == "trial"]
    assert [e["status"] for e in samples] == [
        "stale", "invalid", "stale", "missing", "validate",
        "stale", "stale", "retain", "stale", "keep"]
    retained, = [e for e in samples if e["status"] == "retain"]
    assert retained["targets"] == ["E5"] and retained["candidate"]["ids"] == ["E2", "E5"]
    assert "E5" not in retained["incumbent"]["ids"]
    assert retained["parent"] == 0 and retained["version"] == 1
    assert [e["author"] for e in events if e["action"] == "compose"] == [
        False, True, True, False, True, False]
    assert [e["ids"] for e in events if e["action"] == "withdraw"] == [["E2"]]
    html = log.parent / "replay.html"
    data = html.read_text().split('id="data">', 1)[1].split("</script>", 1)[0]
    assert json.loads(data) == [dict(name=log.name, events=events)]
    print("Redacted replay", html, "retention at event", retained["seq"] + 1)


def main():
    if not __debug__ or os.environ.get("OBS_COUNTED_TURNS") != "1":
        raise RuntimeError("Enable assertions and OBS_COUNTED_TURNS")
    path = Path(tempfile.mkdtemp(prefix="views-", dir=os.environ["OBS_ALLOCATION_DIR"]))
    os.environ["OBS_VIEW_TRACE"] = str(path / "context-replay")
    print(path, flush=True)
    requests = []
    proposals = iter([BAD, RULE, SHORT])

    def answer(messages):
        requests.append(messages)
        if "Revise your evidence ranking" in messages[-1]["content"]:
            return next(proposals)
        return "east" if any("East permitted." in m["content"] for m in messages) else "west"

    with fixture(answer), a.solve.BridgeSessions(path) as sessions:
        if not os.environ.get("OBS_FIXTURE_PORT"):
            raise RuntimeError("Expected the loopback fixture")
        control(path, sessions, requests)
    replay(path)


if __name__ == "__main__":
    main()
