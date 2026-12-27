"""Compare local tokenizer counts with archived provider receipts. No completions."""
import argparse
from collections import Counter
import gzip
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from meter import count, Limits, packet, require


def read(path):
    with gzip.open(path) as f:
        return json.load(f)


def audit(paths):
    rows = []
    failures = Counter()
    seen = set()
    for path in sorted(paths):
        source = read(path)
        key = source["requestId"]
        require(key not in seen, "Duplicate request")
        seen.add(key)
        prefix = path.name.removesuffix(".request.json.gz")
        reply = path.with_name(prefix + ".response.json.gz")
        failure = path.with_name(prefix + ".failure.json.gz")
        require(reply.exists() != failure.exists(), "Missing or duplicate terminal")
        end = read(reply if reply.exists() else failure)
        require(key == end["requestId"], "Receipt mismatch")
        # Validate the archived 8192 limit before testing the candidate profile.
        original = packet(source["request"], Limits(131072, output=8192))
        body = packet(dict(original, max_tokens=12288), Limits(131072))
        at = time.monotonic()
        n = count(body)
        elapsed = time.monotonic() - at
        if failure.exists():
            failures[end["error"]] += 1
        usage = end.get("response", {}).get("usage")
        require(failure.exists() or usage, "No usage on a terminal reply")
        rows.append(dict(id=key, predicted=n, reported=usage and usage["prompt_tokens"],
                         completion=usage and usage["completion_tokens"],
                         tools=len(body.get("tools", [])), seconds=elapsed))
    require(rows, "No archived requests")
    paired = [r for r in rows if r["reported"] is not None]
    errors = [abs(r["reported"] - r["predicted"]) for r in paired]
    return dict(requests=len(rows), paired=len(paired), matched=errors.count(0),
                failures=dict(failures), max_delta=max(errors), peak=max(r["predicted"] for r in rows),
                seconds=sum(r["seconds"] for r in rows), rows=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ddb", type=Path)
    parser.add_argument("acp", type=Path)
    opt = parser.parse_args()
    data = dict(ddb=audit(opt.ddb.glob("model-traces/*/*.request.json.gz")),
                acp=audit(opt.acp.glob("*/autolith/*/agent/workspaces/*/observations/"
                                       "model-traces/*/*.request.json.gz")))
    print(json.dumps(data, indent=2))
    require(all(v["max_delta"] == 0 for v in data.values()), "Count mismatch")
