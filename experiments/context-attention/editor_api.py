"""Local Soul editor API for the live experiment runners."""
import json
import os
from pathlib import Path
from urllib.parse import urlparse
from urllib.request import Request, urlopen


def api(op, **fields):
    endpoint = os.environ["LAIN_EDITOR_API_URL"]
    if urlparse(endpoint).hostname not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("This runner expects the local editor runtime endpoint")
    token = Path(os.environ["LAIN_EDITOR_CREDENTIAL_FILE"]).read_text().strip()
    req = Request(endpoint, json.dumps(dict(op=op, **fields)).encode(),
                  {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    with urlopen(req, timeout=100) as response:
        receipt = json.load(response)
    if not receipt.get("ok"):
        raise RuntimeError(receipt.get("error"))
    return receipt["result"]


def identity(status):
    return {key: status[key] for key in ("sessionId", "generation", "runId")}


def with_textbox(source):
    form = "(interact (textbox chat-io))"
    if any(line.lstrip().startswith("(interact ") for line in source.splitlines()):
        return source
    return source + "\n" + form
