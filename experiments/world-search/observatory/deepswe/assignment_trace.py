"""Join a changed assignment to its actual delivery without publishing the text.

The streaming projection only observes a board. Replay also has the client
requests matched to provider traffic by the independent dispatch audit.
An order, a grant and a delivered prompt are different events.
"""
import json

from observe_pilot import ROLES, choose, count, ms, require


def assignments(brief):
    """Only supervised boards with aligned columns describe named assignments."""
    cols = ("owners","states","milestones","replies","save-due-ms")
    if not isinstance(brief,dict) or not all(isinstance(brief.get(k),list) for k in cols):
        return {}
    rows = {}
    for role, state, task, note, due in zip(*(brief[k] for k in cols), strict=True):
        role = choose(role,ROLES)
        require(role not in rows and isinstance(task,str) and isinstance(note,str))
        rows[role] = dict(state=state,milestone=task,reply=note,deadline=count(due))
    return rows


class AssignmentChanges:
    """Compare successive scheduled boards using only the visible signal links."""
    def __init__(self):
        self.previous = {}
        self.seen = set()

    def observe(self, raw, row):
        old = {} if raw.get("source") else self.previous
        brief = raw["decision"].get("brief")
        self.previous = assignments(brief) if isinstance(brief,dict) and "planner-until-ms" in brief else {}
        fresh = [k for k in row.get("signalActions",()) if k not in self.seen]
        self.seen.update(fresh)
        if not fresh:
            return
        # The order observed the signal. Correlation alone doesn't identify
        # which rule changed the assignment. Never forward field values.
        for role, task in self.previous.items():
            prior = old.get(role)
            if prior and prior!=task:
                fields = [k for k in task if task[k]!=prior[k]]
                row.setdefault("assignmentChanges",[]).append(dict(
                    role=role,fields=fields,before=prior["deadline"],due=task["deadline"],signals=fresh))


def annotate_changes(journal, events, sent=None):
    """Match changes to the worker's own grant and verified provider request."""
    if sent is None:
        return events
    orders = iter(e for e in journal if e["kind"]=="order")
    requests = iter(e for e in journal if e["kind"]=="model_request")
    changes, bindings, grants = {}, {}, {}
    previous = {}
    for i, e in enumerate(events):
        if e["k"]=="order":
            raw = next(orders)
            d = raw["decision"]
            require(ms(raw["seconds"])==e["t"] and d["status"]==e["status"])
            if e["status"]!="scheduled":
                continue
            if raw.get("source"):
                previous, changes = {}, {}
            current = assignments(d.get("brief")) if e.get("supervision") else {}
            for role in list(changes):
                if current.get(role)!=previous.get(role):
                    del changes[role]
            for label in e.get("assignmentChanges",()):
                changes[label["role"]]=(i,label)
            grants[i]=(current,dict(changes))
            previous=current
        elif e["k"]=="request":
            raw = next(requests)
            require(raw["role"]==e["r"] and ms(raw["seconds"])==e["t"])
            bindings[i]=raw["id"]
        elif e["k"]=="context" and sent is not None:
            role=e["r"]
            request=e["request"]
            grant=events[request].get("grant")
            uid=bindings[request]
            if grant not in grants or uid not in sent:
                continue
            current,pending=grants[grant]
            if role not in pending:
                continue
            header=json.loads(sent[uid]["request"]["messages"][2]["content"])
            brief=header["experiment"]["brief"]
            require(header["worker"]==role and assignments(brief)[role]==current[role])
            if "plan-readers" in brief and role not in brief["plan-readers"]:
                require("question" not in brief and "plan_reference" not in header and "policy" not in header)
            index,label=pending[role]
            require(index<=grant<request<i and events[index]["t"]<=e["t"])
            e["assignmentReceived"]=dict(order=index,fields=label["fields"],due=label["due"],
                                         delay=e["t"]-events[index]["t"])
    require(next(orders,None) is None and next(requests,None) is None)
    return events
