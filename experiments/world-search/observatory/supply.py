"""Private, process-independent inference commitments and owned tool handles.

Each database represents one physical provider. The store knows capacities,
request IDs, costs and receipts. Lain still chooses teams, grants and retries.
"""
from contextlib import closing, contextmanager
import fcntl
import os
from pathlib import Path
import re
import sqlite3
import uuid

from meter import natural, require, valid_usage


class Supply:
    @classmethod
    def create(cls, folder, slots):
        require(natural(slots) and 1<=slots<=4,"Invalid slot ceiling")
        root = Path(folder)
        root.mkdir(mode=0o700)
        path = root/"supply.db"
        path.touch(mode=0o600,exist_ok=False)
        with closing(sqlite3.connect(path)) as db, db:
            db.executescript("""
                CREATE TABLE provider (slots INTEGER NOT NULL);
                CREATE TABLE owners (id TEXT PRIMARY KEY, detached INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE calls (id TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES owners(id),
                  prompt INTEGER NOT NULL, cap INTEGER NOT NULL, completion INTEGER, finish TEXT);
                CREATE INDEX occupied ON calls(owner) WHERE completion IS NULL;
                CREATE TABLE tools (name TEXT PRIMARY KEY, owner TEXT NOT NULL REFERENCES owners(id),
                  image TEXT NOT NULL, cid TEXT UNIQUE, removed INTEGER NOT NULL DEFAULT 0);
            """)
            db.execute("INSERT INTO provider VALUES (?)",(slots,))
        return cls(root)

    def __init__(self, folder):
        self.root = Path(folder).resolve(strict=True)
        self.uri = (self.root/"supply.db").as_uri()+"?mode=rw"
        with self.transaction() as db:
            (self.slots,), = db.execute("SELECT slots FROM provider")

    @contextmanager
    def transaction(self):
        # A check followed by a reservation must be one transaction, even
        # across simultaneous owners. A missing database is never recreated.
        with closing(sqlite3.connect(self.uri,uri=True)) as db, db:
            db.execute("PRAGMA foreign_keys=ON")
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db

    @contextmanager
    def owner(self):
        token = uuid.uuid4().hex
        with (self.root/token).open("xb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            with self.transaction() as db:
                db.execute("INSERT INTO owners(id) VALUES (?)",(token,))
            try:
                yield Account(self,token)
            finally:
                self._detach(token)

    def _detach(self, token):
        with self.transaction() as db:
            require(db.execute("UPDATE owners SET detached=1 WHERE id=?",(token,)).rowcount==1,
                    "Unknown owner")

    def recover(self, token, retire):
        """A missing heartbeat, stale PID or elapsed deadline cannot prove exit.
        An acquired lifetime lock fences the old owner before any cleanup.
        """
        require(isinstance(token,str) and re.fullmatch("[a-f0-9]{32}",token),"Invalid owner")
        with (self.root/token).open("rb") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
            self._detach(token)
            with self.transaction() as db:
                tools = list(db.execute("SELECT name,image,cid FROM tools WHERE owner=? AND removed=0",
                                        (token,)))
            errors = []
            for name,image,cid in tools:
                try:
                    retire(token,name,image,cid)
                    with self.transaction() as db:
                        db.execute("UPDATE tools SET removed=1 WHERE owner=? AND name=?",(token,name))
                except Exception as exc:
                    errors.append(exc)
            if errors:
                raise RuntimeError("Tool retirement incomplete") from errors[0]
            return len(tools)

    def outstanding(self, token):
        """Only for the trusted provider adapter. Keep identifiers private."""
        with self.transaction() as db:
            return [r[0] for r in db.execute(
                "SELECT id FROM calls WHERE owner=? AND completion IS NULL",(token,))]

    def charges(self, token):
        with self.transaction() as db:
            calls,spent,held,busy = db.execute("""
                SELECT count(*), coalesce(sum(prompt+completion),0),
                  coalesce(sum(prompt+cap) FILTER (WHERE completion IS NULL),0),
                  count(*) FILTER (WHERE completion IS NULL) FROM calls WHERE owner=?
            """,(token,)).fetchone()
            return dict(calls=calls,used=spent,held=held,busy=busy)

    def _settle(self, token, uid, usage, finish, detached, *, withdrawn=False):
        with self.transaction() as db:
            row = db.execute("""SELECT prompt,cap FROM calls JOIN owners ON calls.owner=owners.id
                WHERE calls.id=? AND calls.owner=? AND completion IS NULL AND owners.detached=?""",
                (uid,token,int(detached))).fetchone()
            if row is None:
                return False
            require(valid_usage(*row,usage,finish,withdrawn=withdrawn),"Invalid provider usage")
            db.execute("UPDATE calls SET completion=?,finish=? WHERE id=?",
                       (usage["completion_tokens"],finish,uid))
            return True

    def confirm(self, token, receipt):
        """Consume a trusted provider's terminal receipt for a detached owner.
        No agent, workspace, prompt or public replay can call this method.
        """
        if receipt.get("state")!="released":
            return False
        return self._settle(token,receipt["request-id"],receipt["usage"],receipt["finish"],True)


class Account:
    def __init__(self, store, token):
        self.store, self.token, self.slots = store,token,store.slots
        self.pid = os.getpid()

    def check(self, db):
        require(os.getpid()==self.pid and
                db.execute("SELECT detached FROM owners WHERE id=?",(self.token,)).fetchone()==(0,),
                "Inactive owner")

    def reserve(self, uid, prompt, output):
        require(isinstance(uid,str) and uid and natural(prompt) and prompt and natural(output)
                and output and prompt+output<=131072,"Invalid provider reservation")
        with self.store.transaction() as db:
            self.check(db)
            if db.execute("SELECT 1 FROM calls WHERE id=?",(uid,)).fetchone():
                return "duplicate"
            if db.execute("SELECT count(*) FROM calls WHERE completion IS NULL").fetchone()[0]>=self.slots:
                return "slots"
            db.execute("INSERT INTO calls(id,owner,prompt,cap) VALUES (?,?,?,?)",
                       (uid,self.token,prompt,output))
            return None

    def snapshot(self):
        with self.store.transaction() as db:
            self.check(db)
            outside,lost = db.execute("""
                SELECT count(*),coalesce(sum(detached),0) FROM calls JOIN owners ON calls.owner=owners.id
                WHERE completion IS NULL AND calls.owner!=?
            """,(self.token,)).fetchone()
            return dict(limit=self.slots,outside=outside,unresolved=lost)

    def settle(self, uid, usage, finish):
        require(os.getpid()==self.pid and self.store._settle(self.token,uid,usage,finish,False),
                "Stale settlement")

    def tool(self, image):
        require(re.fullmatch("sha256:[0-9a-f]{64}",image),"Expected immutable image ID")
        name = "lain-tool-"+uuid.uuid4().hex
        with self.store.transaction() as db:
            self.check(db)
            db.execute("INSERT INTO tools(name,owner,image) VALUES (?,?,?)",(name,self.token,image))
        return name

    def bind(self, name, cid):
        require(re.fullmatch("[0-9a-f]{64}",cid),"Expected full container ID")
        with self.store.transaction() as db:
            self.check(db)
            require(db.execute("UPDATE tools SET cid=? WHERE owner=? AND name=? AND cid IS NULL",
                               (cid,self.token,name)).rowcount==1,"Unknown or repeated tool")
