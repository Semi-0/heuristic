"""Echo bounded public numeric observations to one resampling policy.

The solver and its lease checks are unchanged. No callback, private text,
ticket or executable expression crosses this boundary.
"""
from solve_session import measurement_columns


def register_channel(send):
    """Wrap one counted SolveSession's order port, before the first order."""
    saved = None

    def request(op, **payload):
        nonlocal saved
        if op != "order":
            return send(op, **payload)
        # A counted session makes a fresh observation dict per order. Annotate
        # that dict so the journal and the evaluator see the very same sample.
        board = payload["observations"]
        if "registers" in board or "measurements" in board:
            raise ValueError("This channel owns its measurement port")
        board["registers"] = 1
        if saved and payload.get("source") is None and not payload.get("recover"):
            board["measurements"] = measurement_columns(saved)
        answer = send(op, **payload)
        if answer["status"] == "scheduled":
            # A new declaration sees no old registers. It may seed its own.
            # Ignore ordinary advisory fields, including other kinds of lists.
            values = {k: v for k, v in answer.get("brief", {}).items() if k.startswith("save-")}
            saved = None
            if values and (answer.get("resample") is True or payload.get("source")):
                # The observation port requires aligned numeric vectors. Pad
                # only at the end. Each reader owns its declared field widths.
                try:
                    width = max(len(v) for v in values.values())
                    saved = measurement_columns({k: v + [0] * (width-len(v))
                                                 for k, v in values.items() if v})
                    if len(saved) != len(values):
                        saved = None
                except (TypeError, ValueError):
                    # An ordinary brief can have arbitrary field names.
                    # Never abort a lease already granted for a malformed hint.
                    saved = None
        return answer

    return request


class RegisteredOwner:
    """Add the observation port inside the ordinary owner's guarded channel."""
    def __init__(self, owner):
        self.owner = owner

    def channel(self, send):
        return register_channel(self.owner.channel(send))

    def __getattr__(self, key):
        return getattr(self.owner, key)
