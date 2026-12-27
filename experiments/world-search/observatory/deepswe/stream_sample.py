"""Known inputs for the paired shell-output controls and their offline auditor."""
from dialogue_sample import policy

RULE = policy("right","right")[0]
MARKER = "00 2a ff"
OFFSET = 16384
# Both commands return a nonzero exit and the same useful observation.
# Only the long one needs a page from inside the stdout window.
SHORT = r"printf '\000\052\377' | od -An -tx1; echo diagnostic >&2; exit 7"
LONG = r"""printf 'Result at byte 16384\n'
head -c 16363 /dev/zero | tr '\000' ' '
printf '\000\052\377' | od -An -tx1
head -c 33554432 /dev/zero | tr '\000' ' '
head -c 16777216 /dev/zero | tr '\000' ' ' >&2
echo diagnostic >&2
exit 7"""
