"""Replay a contradicted prediction and its repair through the installed SCC client."""
import json
from pathlib import Path
import sys
import agenda_control as control
from observe_pilot import project


class Checks(control.Local):
    def launch(self, role, command):
        if role=="tool" and command in {"check-41","check-42"}:
            folder = self.ids[role]
            actual = int((folder/"unit").read_text()) * int((folder/"value").read_text())
            self.emit(role,"launched")
            self.jobs[role] = (int(actual!=int(command[6:])), b"local comparison", b"")
        else:
            super().launch(role,command)


def responses():
    def reply(**action):
        return dict(text=json.dumps(action),completion=1)
    return dict(architect=[reply(action="start",workers={"tool":"check-41"},checks=["tool"],
                                notes={"tool":"Test whether 41 is the product. If false test 42."})]
                + [reply(action="yield"),reply(action="yield"),
                   reply(action="signal",name="note",to=["tool"],cite=["turn-6"],
                         message="Use the local product test.")] + [reply(action="yield") for _ in range(7)],
                tool=[reply(action="share",command="check-42",signal=dict(
                          name="probe",to=["architect"],message="Check whether 42 is the product.")),
                      reply(action="signal",name="review",to=["architect"],message="Which check applies?"),
                      reply(action="inspect",command="commit-product",output_limits={"tool":32768}),
                      reply(action="inspect",draft="draft-2"),reply(action="submit")])


def verify(path):
    events = [json.loads(s) for s in (path/"events.jsonl").read_text().splitlines()]
    trials = [r["decision"]["trials"] for r in events if r["kind"]=="order" and "trials" in r["decision"]]
    assert trials==[[[],["tool"]],[["tool"],[]]],trials
    checks = [(r["probe"],r["exit"]) for r in events if r["kind"]=="output" and "probe" in r]
    assert len(checks)==2 and checks[0][0]<checks[1][0] and [code for _,code in checks]==[1,0]
    turns = [(r["role"],json.loads((path/(r["id"]+".json")).read_text()))
             for r in events if r["kind"]=="model_request"]
    messages = [json.loads(m[2]["content"]) for role,m in turns if role=="tool"]
    assert messages[0]["experiment"]["brief"]["replies"][2].startswith("Prediction failed")
    assert messages[1]["experiment"]["brief"]["replies"][2].startswith("Prediction held")
    assert all(m["goal_context"]["opening"]["ref"]=="turn-2" for m in messages)
    assert messages[2]["goal_context"]["status"]=="pending"
    latest = messages[-1]["goal_context"]
    assert latest["status"]=="answered" and latest["answer"]["needs"]==["turn-6"]
    assert latest["answer"]["source"]=="architect"
    worker = [m for role,m in turns if role=="tool"]
    assert any(msg["role"]=="assistant" and "check-42" in msg["content"] for msg in worker[1])
    assert any(msg["role"]=="assistant" and "output_limits" in msg["content"]
               and "commit-product" in msg["content"] for msg in worker[3])
    assert any('"draft-2"' in msg["content"] and "confirmation" in msg["content"] for msg in worker[3])
    errors = [i for i,r in enumerate(events) if r.get("fault")=="invalid-action"]
    assert len(errors)==1 and events[errors[0]]["role"]=="tool"
    assert sum(r["kind"]=="launched" for r in events[errors[0]:])==1
    planner = [m for role,m in turns if role=="architect"]
    assert any(json.loads(m[2]["content"]).get("goal_context",{}).get("queries")
               for m in planner[1:])
    assert all("study:run" in json.dumps(m) for m in planner)
    assert any("Check whether 42 is the product." in json.dumps(m[3:]) for m in planner)
    graph = project(events,0)
    tests = [i for i,row in enumerate(graph) if "probeFrom" in row]
    assert len(tests)==2 and [graph[i]["exit"] for i in tests]==[1,0]
    assert [row["tested"] for row in graph if "tested" in row]==[[i] for i in tests]
    assert "check-41" not in json.dumps(graph) and "Check whether" not in json.dumps(graph)
    assert "Which check" not in json.dumps(graph) and "local product" not in json.dumps(graph)
    assert "commit-product" not in json.dumps(graph) and "draft-2" not in json.dumps(graph)
    (path/"graph.json").write_text(json.dumps(graph,indent=2))
    for edit in ("exit","probe"):
        changed = [dict(row) for row in events]
        result = next(row for row in changed if "probe" in row)
        result[edit] = 0 if edit=="exit" else 999
        try:
            project(changed,0)
        except ValueError:
            continue
        raise AssertionError("Mismatched test receipt accepted")
    print("PASS actual planner and worker contexts, counterexample, changed prediction and verified repair")


if __name__=="__main__":
    path = Path(sys.argv[1])
    control.exercise(path,assembly="full_solve",responses=responses,workspaces=Checks,
                     revisions=0,seconds=600)
    verify(path)
