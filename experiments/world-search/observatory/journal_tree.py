"""Private replay of one append-only solve. No policy or public projection.

Events and provider traces keep their original IDs. Each node is one actor
in one dispatch, including the root. The private memory store holds the
exact accepted entries independently of prompt selection or trace sampling.
"""
from dataclasses import dataclass, field
from hashlib import sha256
import gzip
import json
import os


class Memory:
    """Trusted solve boundary. Bind the reader from its grant, never from model text."""

    def __init__(self, path):
        self.path = path / "memory"
        self.entries = {}
        self.withdrawn = set()

    def save(self, entry):
        raw = json.dumps(entry, ensure_ascii=False, separators=(",", ":")).encode()
        digest = sha256(raw).hexdigest()
        self.path.mkdir(mode=0o700, exist_ok=True)
        fd = os.open(self.path / digest, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(raw)
        self.index(entry["id"], digest, raw)
        return digest

    def index(self, key, digest, raw=None):
        if (key in self.entries or not isinstance(digest, str) or len(digest) != 64
                or any(c not in "0123456789abcdef" for c in digest)):
            raise ValueError("Invalid archive reference")
        if raw is None:
            raw = (self.path / digest).read_bytes()
        if sha256(raw).hexdigest() != digest:
            raise ValueError("Changed observation")
        entry = json.loads(raw)
        if entry["id"] != key:
            raise ValueError("Mismatched observation")
        self.entries[key] = entry

    def visible(self, reader):
        # Dependencies precede their consequences. Missing, private, cyclic
        # and withdrawn premises cannot provide support to this reader.
        result = {}
        for key, entry in self.entries.items():
            if (key not in self.withdrawn and reader in entry["readers"]
                    and all(parent in result for parent in entry["needs"])):
                result[key] = entry
        return result

    def recall(self, reader, key):
        return self.visible(reader)[key]["text"]

    def supports(self, readers, refs):
        """Check all premises for every recipient, including the author."""
        return all(self.visible(reader).keys() >= set(refs) for reader in readers)

    def refs(self, reader, fields=()):
        """A plan can name projections, never storage keys or a different reader."""
        columns = [name for name in ("worker", "exit", "unverified_label") if name in fields]
        return [dict(id=k, kind=e["kind"], **{n:e[n] for n in columns if n in e})
                for k, e in self.visible(reader).items()]


@dataclass
class Journal:
    """One recursive form. Parent and dispatch are references, never reader grants."""
    role: str
    parent: str | None = None
    dispatch: str | None = None
    job: str | None = None
    children: list = field(default_factory=list)
    events: list = field(default_factory=list)
    evidence: list = field(default_factory=list)


class History:
    """Local operator view. Only Memory.recall and refs cross the reader boundary."""

    def __init__(self, path):
        self.memory = Memory(path)
        self.path, self.traces = path, None
        self.events = {}
        self.nodes = {"goal": Journal("goal")}
        self.owners = {}
        self.leases = {}
        self.current = {"goal": "goal"}
        self.failures, self.jumps, self.refutations = {}, {}, {}
        self.author = "goal"
        self.last = {}
        with (path / "events.jsonl").open() as stream:
            for line in stream:
                self.append(json.loads(line))

    def child(self, parent, dispatch, role, job=None):
        key = dispatch + "/" + role
        if key in self.nodes:
            raise ValueError("Duplicate dispatch")
        self.nodes[key] = Journal(role, parent, dispatch, job)
        self.nodes[parent].children.append(key)
        self.current[role] = key
        return key

    def append(self, row):
        uid, role, kind = row["id"], row["role"], row["kind"]
        if uid in self.events or row["after"] != self.last.get(role):
            raise ValueError("Broken actor history")
        self.events[uid] = row
        self.last[role] = uid
        node = self.current.get(role, "goal")
        if "request" in row and isinstance(row["request"], str):
            node = self.owners.get(row["request"], node)
        if isinstance(row.get("lease"), list):
            node = self.leases.get(tuple(row["lease"]), node)
        if kind == "model_request" and "origin" in row:
            node = self.child(self.owners[row["origin"]], uid, role)
            self.leases[tuple(row["lease"])] = node
        self.owners[uid] = node
        self.nodes[node].events.append(uid)
        if kind == "order" and row["decision"]["status"] == "scheduled":
            if role != "goal":
                self.author = node
            decision = row["decision"]
            hints = decision.get("brief") or {}
            jobs = {}
            if (isinstance(hints, dict) and isinstance(hints.get("owners"), list)
                    and isinstance(hints.get("jobs"), list)
                    and all(isinstance(s, str) for s in hints["owners"] + hints["jobs"])):
                jobs = dict(zip(hints["owners"], hints["jobs"]))
            for issue in decision["issued"]:
                worker = issue["role"]
                prior = self.current.get(worker)
                job = jobs.get(worker)
                if (prior is None or self.nodes[prior].job != job
                        or (role != "goal" and prior != node and self.nodes[prior].parent != node)):
                    prior = self.child(self.author, uid, worker, job)
                self.leases[tuple(issue["request"])] = prior
        elif kind == "direct":
            self.author = node
            for worker in row["workers"]:
                self.child(node, uid, worker)
        elif kind == "checked" and row.get("passed") is False and "digest" in row:
            self.failures[role,row["digest"]] = node
        elif kind == "backjump" and "digest" in row:
            owner = self.failures.pop((role,row["digest"]), None)
            if owner is not None:
                self.jumps[row["digest"]] = (role,owner)
        elif kind == "archive" and "refutation" in row and "memory" not in row:
            raise ValueError("Missing refutation archive")
        elif kind == "archive" and "memory" in row:
            key = row["receipt"]["id"]
            self.memory.index(key, row["memory"])
            entry = self.memory.entries[key]
            if entry["kind"]=="refutation" and key in self.jumps:
                worker, owner = self.jumps.pop(key)
                audience = entry["readers"]
                binding = dict(worker=worker, readers=audience)
                if (role!="goal" or not isinstance(audience,list)
                        or not all(isinstance(s,str) for s in audience) or len(set(audience))!=len(audience)
                        or entry.get("worker",worker)!=worker or worker not in audience
                        or row.get("refutation",binding)!=binding):
                    raise ValueError("Refutation does not match the failed check")
                if "refutation" in row:
                    body = json.loads(entry["text"])
                    if (not isinstance(body,dict) or body.get("ref")!=key or entry.get("worker")!=worker
                            or body.get("worker")!=worker or body.get("refuted")!=entry["subject"]):
                        raise ValueError("Changed refutation scope")
                self.nodes[owner].evidence.append(key)
                self.refutations[uid] = binding
            elif "refutation" in row:
                raise ValueError("Missing failed check and backjump")
        elif kind == "retraction":
            self.memory.withdrawn.update(row["receipt"]["withdrawn"])
        elif kind == "evidence":
            self.nodes[node].evidence.append(row["ref"])

    def observations(self):
        """Resolve old archival receipts without rewriting the input log.
        Only the operator learns provenance inferred from the old chain."""
        for uid,row in self.events.items():
            if uid in self.refutations and "refutation" not in row:
                yield dict(row,refutation=self.refutations[uid],legacy=True)
            else:
                yield row

    def walk(self, node="goal"):
        pending = [node]
        while pending:
            key = pending.pop()
            yield key, self.nodes[key]
            pending.extend(reversed(self.nodes[key].children))

    def recall(self, node, key):
        return self.memory.recall(self.nodes[node].role, key)

    def turns(self, node):
        """Operator replay only. Join by request ID, never by order or filename.

        A cancelled request can have a recorded prompt and no delivered reply.
        The model-facing memory API does not expose these private transcripts.
        """
        wanted = {uid for uid in self.nodes[node].events
                  if self.events[uid]["kind"] == "model_request"}
        if self.traces is None:
            self.traces = {}
            for file in (self.path/"model-traces").glob("*/*.request.json.gz"):
                with gzip.open(file) as stream:
                    request = json.load(stream)
                uid = request["requestId"]
                if uid in self.traces or uid not in self.events:
                    raise ValueError("Unbound or duplicate transcript")
                self.traces[uid] = file
        for uid in self.nodes[node].events:
            if uid not in wanted:
                continue
            file = self.traces.get(uid)
            if file is None:
                raise KeyError("No recorded model request")
            with gzip.open(file) as stream:
                request = json.load(stream)
            if request["requestId"] != uid:
                raise ValueError("Changed transcript")
            reply = None
            receipt = file.with_name(file.name.replace(".request.", ".response."))
            if receipt.exists():
                with gzip.open(receipt) as stream:
                    result = json.load(stream)
                if result["requestId"] != uid or result["call"] != request["call"]:
                    raise ValueError("Mismatched transcript")
                reply = result["response"]["text"]
            yield dict(id=uid, messages=request["request"]["messages"], reply=reply)
