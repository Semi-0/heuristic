"""Display the authorized question at the decision point, after selected evidence.

This port runs inside the existing audience projection, before token counting.
It never requests evidence, grants an action or chooses a response.
"""
import json


def question_channel(send):
    def request(op, **payload):
        if op == "start":
            call = payload["call"]
            turn = call.get("turn", {})
            updates = turn.get("updates", [])
            if turn.get("protocol") and len(updates) == 1 and not turn.get("after"):
                header = json.loads(updates[0]["content"])
                brief = header.get("experiment", {}).get("brief", {})
                question = brief.get("question")
                worker = payload["lease"][1]
                readers = brief.get("plan-readers")
                if (header.get("purpose") == "consult" and header.get("worker") == worker
                        and isinstance(readers,list) and worker in readers
                        and isinstance(question,str) and question.strip()):
                    prompt = ("Planner review. Choose one JSON action for this turn. "
                              "Only signal, yield or revise are available. Worker commands are unavailable. "
                              "Recorded requests describe earlier decisions.\n"+question)
                    end = dict(role="user",content=prompt)
                    payload["call"] = dict(call,turn=dict(turn,after=[end]))
        return send(op,**payload)
    return request
