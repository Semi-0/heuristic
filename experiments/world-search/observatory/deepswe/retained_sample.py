"""Synthetic puzzle shared by the two transports. The target varies with each fixture."""
import re
from dialogue_sample import PRIVATE
from fixture import INIT, VERIFY

GOAL = ("Run /tmp/diagnose once. Recover the nine bytes at the indicated offset in its output. "
        "Commit those binary bytes as result.bin in /app.")
COMMAND = "/tmp/diagnose"
OFFSET = 24 * 1024 * 1024
CAP = 64 * 1024 * 1024
HEADER = f"Read bytes at offset {OFFSET}\n"
END = "diagnostic\n"


def install(target):
    if not re.fullmatch("00[0-9a-f]{16}",target):
        raise ValueError("Invalid fixture bytes")
    return f"""
cat >/tmp/diagnose <<'PROBE'
#!/bin/bash
set -eu
printf '{HEADER.rstrip()}\\n'
head -c {OFFSET-len(HEADER)} /dev/zero | tr '\\000' ' '
echo '{target}'
head -c {OFFSET} /dev/zero | tr '\\000' ' '
echo diagnostic >&2
exit 7
PROBE
chmod +x /tmp/diagnose
"""


def verifier(target):
    install(target)
    return VERIFY.replace("bytes([0, 42, 255])",f'bytes.fromhex("{target}")')


def location(preview):
    match = re.match(r"Read bytes at offset (\d+)\n",preview)
    if not match:
        raise ValueError("Missing range hint")
    return int(match[1])


def commit(page):
    """Build the edit only from the bytes that reached this turn."""
    match = re.match(r"^([0-9a-f]{18})\n",page)
    if not match:
        raise ValueError("No complete witness")
    octal = "".join(f"\\{n:03o}" for n in bytes.fromhex(match[1]))
    return ("set -eu; grep -qx private-marker /tmp/observation; "
            f"printf '{octal}' >result.bin; git add result.bin; git commit -qm change; "
            "printf dirty >result.bin; echo committed")
