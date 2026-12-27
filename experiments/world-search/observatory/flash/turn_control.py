"""Count locally and exercise the real solve port with scripted completions only."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import urllib.request

from test_port import a, fixture, HERE, LIBRARY, SolveSession


def trace(path):
    with gzip.open(path) as src:
        return json.load(src)


def measure(request):
    body = dict(model=request["model"], messages=request["messages"],
                chat_template_kwargs=request["chat_template_kwargs"],
                add_generation_prompt=True, add_special_tokens=False)
    req = urllib.request.Request("http://127.0.0.1:18320/tokenize", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=30) as resp:
        row = json.load(resp)
    assert row["count"] == len(row["tokens"])
    return row["count"]


def saved(history):
    archived = {}
    for f in (history / "model-traces").glob("*/*.request.json.gz"):
        event = trace(f)
        req = event["request"]
        ms = req["messages"]
        if ms[0]["content"].strip() != a.AUTHOR_PROMPT.strip():
            continue
        reply = f.with_name(f.name.replace("request", "response"))
        if reply.exists():
            r = trace(reply)
            assert event["requestId"] == r["requestId"]
            response = r["response"]
            assert measure(req) == response["usage"]["prompt_tokens"]
            archived[ms[1]["content"], len(ms)] = ms, response
    assert len(archived) == 3
    goal, = [g for g, n in archived if n == 6]
    first, r1 = archived[goal, 3]
    second, r2 = archived[goal, 6]
    assert r1["text"] == "" and r1["finish-reason"] == "length"
    assert r2["text"].strip() == '(list ".")' and r2["finish-reason"] == "stop"
    assert second[3]["content"] == "[empty response]" and "Unknown world cell" in second[4]["content"]
    # Recover the two inputs separately from the original application contract.
    description = goal.removesuffix("\n" + a.actors.GUIDANCE)
    assert description != goal and 'reply "ready"' in goal and "ready" not in description
    boards = [json.loads(ms[-1]["content"].splitlines()[0].removeprefix("Current board "))
              for ms in (first, second)]
    assert boards[1]["rejected"] == 0 and boards[1]["green"] == 1
    return description, goal, boards, r2["text"]


def collect(port, uid):
    until = time.monotonic() + 30
    while time.monotonic() < until:
        ready = port.poll()["ready"]
        if ready:
            done, = ready
            assert done["id"] == uid and done["status"] == "accepted"
            return done["result"]
        time.sleep(.02)
    raise TimeoutError("No scripted completion")


def deadline():
    return int(time.time() * 1000) + 60000


def open_scope(send, first=True):
    state = send("seek", capacity=4, reserve=0)
    root, = [r for r in state["pending"] if r["role"] == "reproduce"]
    state = send("resume", ticket=root["ticket"], value=first)
    job, = state["pending"]
    return job


def replay(path, sessions, record):
    description, goal, boards, listing = record
    journal = a.solve.Journal(path)
    source = (HERE / "authored.lain").read_text()
    with sessions.issue(journal) as send:
        open_scope(send)
        roles = boards[0]["roster"]["authors"] + ["architect"]
        port = SolveSession(send, path, journal.event, roles, 4, source, LIBRARY, counted=True)
        port.remember("protocol", "tools", "project", goal, roles[:-1])
        for i, board in enumerate(boards):
            # Replay only the author's grants. Other roles are unavailable.
            facts = {k: v for k, v in board.items() if k not in ("ready", "running")}
            port.order(["architect"], facts)
            assert list(port.pending) == ["architect"]
            uid = journal.event("architect", "model_request")
            info = port.start_author("architect", uid, deadline(), board=board, contract=a.AUTHOR_PROMPT,
                                     goal=description, subject="project", limit=12288)
            assert info["path"] == "whole" and info["ids"] == []
            result = collect(port, uid)
            assert result["text"] == (listing if i else "")
            decision = port.order(["architect"], facts, source=result["text"], author="architect",
                                  truncated=result["truncated?"])
            assert decision["status"] == "invalid" and port.incumbent == source
        assert port.rejected == 2 and port.revisions == 0
        send("cancel")
    return source


def route(path, sessions):
    # The origin and the chosen road must both be open on the same map.
    roads = {"station": True, "east": True, "west": False}
    old = hashlib.sha256(json.dumps([roads, "west"], sort_keys=True).encode()).hexdigest()
    journal = a.solve.Journal(path)
    source = (HERE.parent / "deepswe" / "author.lain").read_text()
    writer = (HERE.parent / "deepswe" / "writer.lain").read_text()
    roles = ["architect", "writer"]
    facts = dict(roster=dict(authors=["writer"], goals=["route"], done=[], repair=[]),
                 capacity=4, green=0, refutations=1, rejected=0, revisions=0, admitted=0,
                 truncated=0, seconds=0)
    with sessions.issue(journal) as send:
        job = open_scope(send, roads["station"])
        port = SolveSession(send, path, journal.event, roles, 4, source, LIBRARY, counted=True)
        failed = send("resume", ticket=job["ticket"], value=roads["west"], experiment=old)
        repair, = failed["pending"]
        assert repair["kind"] == "repair" and repair["checkpoint"] == job["checkpoint"]
        assert repair["ticket"] != job["ticket"]
        assert send("known", ticket=repair["ticket"], experiment=old)["known"]
        journal.event("writer", "backjump", previous=job["ticket"], ticket=repair["ticket"])
        for i in range(2):
            port.order(roles, facts)
            assert list(port.pending) == ["architect"]
            uid = journal.event("architect", "model_request")
            info = port.start_author("architect", uid, deadline(), board=facts, goal="Find an open route.",
                                     contract="Allocate the route search. Return Lain.",
                                     subject="route", limit=10000)
            assert info["available"] == 0 and info["path"] == "whole"
            proposal = collect(port, uid)
            decision = port.order(roles, facts, source=proposal["text"], author="architect")
            if not i:
                assert decision["status"] == "invalid" and port.incumbent == source
            else:
                assert proposal["text"] == writer and port.incumbent == writer
        assert list(port.pending) == ["writer"] and port.revisions == 1
        port.remember("detour", "tool", "route", "Map marks west closed.", roles)
        port.remember("blocked", "refutation", "route", "The west route failed.", roles, needs=["detour"])
        port.remember("peer", "public", "route", "Peer confirms east is open.", roles)
        port.remember("large", "tool", "route", "Notes. " * 16000, roles)
        port.remember("internal", "tools", "route", "Hidden author instructions.", ["architect"])
        args = dict(subject="route", before=[dict(role="user", content="Pick a route.")])
        uid = journal.event("writer", "model_request")
        lease = port.pending["writer"]
        for pins, limit, expected in [(["internal"], 9000, "missing"), (["peer"], 8192, "overflow")]:
            blocked = port.start_turn("writer", uid, deadline(), pins=pins, limit=limit, **args)
            assert blocked["status"] == expected and not port.active and port.pending["writer"] == lease
        data = port.start_turn("writer", uid, deadline(), pins=["peer"], limit=8500, **args)
        assert data["ids"] == ["detour", "blocked", "peer"] and data["path"] == "ranked"
        assert collect(port, uid)["text"] == "east"
        port.retract("detour")
        port.order(roles, facts)
        uid = journal.event("writer", "model_request")
        data = port.start_turn("writer", uid, deadline(), pins=["peer"], limit=8500, **args)
        assert data["ids"] == ["peer"]
        answer = collect(port, uid)
        assert answer["text"] == "east" and not port.remaining
        # Withdrawing a report from context cannot clear a verified nogood.
        assert send("known", ticket=repair["ticket"], experiment=old)["known"]
        port.verify(send("resume", ticket=repair["ticket"], value=roads[answer["text"]]))
        send("cancel")
    return source


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("history", type=Path)
    args = parser.parse_args()
    if not __debug__ or os.environ.get("OBS_COUNTED_TURNS") != "1":
        raise RuntimeError("Run with assertions and OBS_COUNTED_TURNS=1")
    path = Path(tempfile.mkdtemp(prefix="counted-", dir=os.environ["OBS_ALLOCATION_DIR"]))
    print(path, flush=True)
    record = saved(args.history)
    requests = []
    def answer(messages):
        requests.append(messages)
        if len(requests) == 1:
            return "", "length"
        if len(requests) == 2:
            return record[-1]
        if len(requests) == 3:
            return "(define accepted 0)"
        if len(requests) == 4:
            return (HERE.parent / "deepswe" / "writer.lain").read_text()
        return "east" if any("east is open" in m["content"] for m in messages) else "west"

    with fixture(answer), a.solve.BridgeSessions(path) as sessions:
        if not os.environ.get("OBS_FIXTURE_PORT"):
            raise RuntimeError("Missing scripted endpoint")
        source = replay(path, sessions, record)
        print("Replayed author", flush=True)
        route_source = route(path, sessions)
    assert len(requests) == 6
    for i, ms in enumerate(requests[:2]):
        brief = json.loads(ms[-1]["content"])
        assert "replaces the active policy" in ms[0]["content"]
        assert ms[1]["content"] == record[0] and 'reply "ready"' not in str(ms)
        assert brief["active"] == source and brief["board"]["remaining"] == 3-i
        assert brief["board"]["rejected"] == i and brief["board"]["revisions"] == 0
        if i:
            assert "budget ran out" in brief["diagnostic"] and brief["board"]["green"] == 1
    assert all("Hidden author" not in str(ms) and "Notes." not in str(ms) for ms in requests)
    correction = json.loads(requests[3][-1]["content"])
    assert correction["board"]["rejected"] == 1 and correction["board"]["remaining"] == 2
    assert correction["active"] == route_source and correction["validation-error"] != "none"
    assert "failed validation" in correction["diagnostic"]
    assert "west route failed" in str(requests[4]) and "west" not in str(requests[5])
    events = [json.loads(line) for line in (path / "events.jsonl").read_text().splitlines()]
    projections = [e["projection"] for e in events if e["kind"] == "context"]
    issued = [p for p in projections if p["status"] == "ready"]
    assert [p["status"] for p in projections] == ["ready"]*4 + ["missing","overflow","ready","ready"]
    traces = [trace(f) for f in (path / "model-traces").glob("*/*.request.json.gz")]
    assert len(traces) == len(requests)
    for packet, ms, event in zip(issued, requests, sorted(traces, key=lambda e: e["atMs"]), strict=True):
        req = event["request"]
        assert req["messages"] == ms and req["max_tokens"] == packet["reserve"] == 8192
        assert measure(req) == packet["tokens"] <= packet["limit"]-packet["reserve"]
    print("Verified", [p["tokens"] for p in issued], "two blocked projections, six scripted calls")


if __name__ == "__main__":
    main()
