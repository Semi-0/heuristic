"""Audit first delivery of a real rejection to the original author."""
import json

from audit_concurrent_feedback import clients
from meter import packet
from question_flash import CASE, require


def review(path,history,agent,control):
    events=list(history.events.values())
    def rows(kind):
        return [r for r in events if r["kind"]==kind]
    author="architect"
    role,operation=control.opening
    entry,=[e for e in rows("evidence") if e.get("category")=="dispatch"]
    ref=entry["ref"]
    opening,submit,review=rows("model_request")[:3]
    direct,=rows("direct")
    launch=rows("launched")[0]
    failure=rows("checked")[0]
    jump=rows("backjump")[0]
    digest=jump["digest"]
    recorded=history.memory.recall(author,ref)
    rejection=history.memory.recall(author,digest)
    require(failure["passed"] is False and failure["digest"]==digest and jump["supports"]==1
            and launch["role"]==submit["role"]==failure["role"]==jump["role"]==role
            and direct["workers"]==[role] and not direct.get("proposal")
            and launch["operation"]==operation and entry["readers"]==[author]
            and json.loads(recorded)==dict(worker=author,ref=ref,
                    requested=[dict(destination=role,command=operation)])
            and json.loads(rejection)["worker"]==role and json.loads(rejection)["ref"]==digest,
            "Unexpected fixed check or dispatch")
    require(opening["role"]==review["role"]==author and review["purpose"]=="consult"
            and history.owners[entry["id"]]==history.owners[opening["id"]]==history.owners[review["id"]]
            and all(ref not in history.memory.visible(r) for r in ("left","right","tool","late")),
            "Different author or shared dispatch")
    ctx,=[r for r in rows("context") if r["request"]==review["id"]]
    issue,=[r for r in rows("order") if any(
        item["request"]==review["lease"] for item in r["decision"].get("issued",()))]
    d=issue["decision"]
    sample=d["observations"]["clock"]
    timeline=d["observations"]["timeline"]
    brief=d["brief"]
    due=int(launch["seconds"]*1000)+900000
    initial=rows("order")[1]["decision"]["brief"]
    require(rows("order")[0]["source"]==agent.initial and initial["save-due-ms"]==[0,due,0,0]
            and initial["states"]==["outside","active","outside","outside"]
            and brief["save-due-ms"]==initial["save-due-ms"]
            and brief["states"]==["outside","paused","outside","outside"]
            and len(d["issued"])==1 and timeline[-1]["source"]==role and timeline[-1]["kind"]=="refutation"
            and not any(e["seconds"]<ctx["seconds"] for e in rows("timer"))
            and failure["seconds"]<=jump["seconds"]<=issue["seconds"]<=review["seconds"]<=ctx["seconds"],
            "Review not tied to fresh evidence")
    body=packet(clients(path,"request")[review["id"]]["request"],control.LIMIT)
    msgs=body["messages"]
    h=json.loads(msgs[2]["content"])
    board=h["experiment"]
    require(h["worker"]==author and h["policy"]==agent.initial and h["clock"]==sample
            and h["plan_reference"]==agent.assembly["review"] and board["brief"]==brief
            and board["events"]==timeline and msgs[1]["content"]==control.goal(CASE)
            and ctx["projection"]["ids"]==[ref,digest] and
            msgs[3:5]==[dict(role="user",content=text) for text in (recorded,rejection)]
            and len(msgs)==6 and msgs[-1]["content"].endswith(brief["question"]),
            "Wrong planner input")
    return dict(ref=ref,recorded=entry["seconds"],launched=launch["seconds"],dueMs=due,
                check=failure["seconds"],jump=jump["seconds"],sampleMs=sample["elapsed-ms"],
                grant=issue["seconds"],request=review["seconds"],context=ctx["seconds"],
                untilMs=brief["planner-until-ms"],prompt=ctx["projection"]["tokens"],
                temperature=body["temperature"],template=body["chat_template_kwargs"],cap=body["max_tokens"])
