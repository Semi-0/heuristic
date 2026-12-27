"""Known synthetic observations, shared with the read-only auditor."""
import json
from pathlib import Path
from fixture import COMMANDS

HERE = Path(__file__).parent

# Only these commands can reach the fixture. The shared discovery includes
# stderr and a nonzero exit. The other workspace has its own private marker.
DISCOVER = r"printf '\000\052\377' | od -An -tx1; echo shared-diagnostic >&2; exit 7"
PRIVATE = "test ! -e result.bin; echo private-marker > /tmp/observation; cat /tmp/observation"
COMMIT = "grep -qx private-marker /tmp/observation; "+COMMANDS["good"]+"; git show HEAD:result.bin | od -An -tx1"


def policy(scout, peer):
    first = (HERE/"discover.lain").read_text().replace('"SCOUT"',json.dumps(scout))
    second = (HERE/"delegate.lain").read_text().replace('"PEER"',json.dumps(peer))
    return first,second
