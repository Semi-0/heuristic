"""Apply a Lain offer's planning audience before token counting.

Keep the complete order and program in the journal. This is a projection
for the current model request. Evidence authorization is unchanged.
"""
from hashlib import sha256
import json


def project(role, header):
    brief = header.get("experiment", {}).get("brief", {})
    readers = brief.get("plan-readers")
    if not isinstance(readers, list) or role in readers:
        return header
    if header["worker"] != role:
        raise ValueError("Turn header does not match the grant")
    view = dict(header)
    # Both the question and its defining program can contain the planner's
    # instructions. Retain the identity of the source for replay.
    source = view.pop("policy", None)
    if source is not None:
        view["policy_sha256"] = sha256(source.encode()).hexdigest()
    public = {k:v for k,v in brief.items() if k != "question"}
    view["experiment"] = dict(header["experiment"], brief=public)
    return view


def scope_channel(send):
    def request(op, **payload):
        if op == "start":
            call = payload["call"]
            turn = call.get("turn", {})
            updates = turn.get("updates", [])
            # The counted portfolio sends one JSON update. Initial prompts,
            # review experiments and unrelated turn formats pass unchanged.
            if len(updates) == 1 and turn.get("protocol"):
                note, = updates
                header = json.loads(note["content"])
                view = project(payload["lease"][1], header)
                if view is not header:
                    update = dict(note, content=json.dumps(view, ensure_ascii=False))
                    payload["call"] = dict(call, turn=dict(turn, updates=[update]))
        return send(op, **payload)
    return request
