"""Keep a settled response revocable until the matching arrival is consumed."""
from collections import deque


def delivery_channel(send):
    """Wrap one serial portfolio effect stream. Only Lain selects the team.

    A single poll can settle several physical leases. The effect loop takes
    one arrival at a time and may admit a new order between them. The ledger
    retains the original settlements. Keep separate delivery envelopes so a
    later withdrawal can discard pending content without changing accounting.
    """
    waiting = deque()
    arrival = None

    def request(op, **payload):
        nonlocal arrival
        if op == "order":
            board = payload["observations"]
            roster = board["roster"]
            if "retained" in roster:
                raise ValueError("Reserved delivery observation")
            queued = [row["lease"][1] for row in waiting if row["status"] == "accepted"]
            if queued:
                board["roster"] = dict(roster, retained=queued)

        result = send(op, **payload)
        if op == "poll":
            envelopes = [dict(row) for row in result["ready"]]
            waiting.extend(envelopes)
            return dict(result, ready=envelopes)

        if op == "order" and result["status"] == "scheduled" and waiting:
            allowed = set(result["offer"]["team"])
            discarded = []
            for row in waiting:
                if row["status"] != "accepted" or row["lease"][1] in allowed:
                    continue
                discarded.append(dict(id=row["id"], lease=row["lease"]))
                row.pop("result")
                row["status"] = "retired"
            if discarded:
                result = dict(result, discarded=discarded)

        if op in ("seek", "resume"):
            if op == "resume" and arrival is not None and payload["ticket"] == arrival:
                if not waiting:
                    raise ValueError("Missing queued delivery")
                row = waiting.popleft()
                expected = ("withdrawn" if row["status"] == "retired" else
                            "reviewed" if row.get("author") else row["lease"][1])
                if payload["value"] != expected:
                    raise ValueError("Out of order delivery")
            arrival = next((p["ticket"] for p in result["pending"]
                            if p["instruction"]["op"] == "arrival"), None)
        return result

    return request
