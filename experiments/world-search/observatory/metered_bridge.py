"""Borrow the trusted interpreter sequentially. Every attempt has its own gateway and traces."""
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import re
import threading

from meter import require


def profile(port, slots):
    """Keep process settings local even when other interpreter owners overlap."""
    env = dict(os.environ,OBS_INFERENCE_PORT=str(port),OBS_INFERENCE_SLOTS=str(slots),
               OBS_COUNTED_TURNS="1",LAIN_FLASH_PROJECTS="0")
    env.pop("OBS_FIXTURE_PORT",None)
    return env


class Interpreter(ExitStack):
    """Reuse the existing BridgeSessions idle check and its one-shot scoped send."""

    def __init__(self, root, slots):
        super().__init__()
        require(type(slots) is int and 1<=slots<=4,"Invalid slot ceiling")
        self.root, self.slots = Path(root), slots
        self.root.mkdir(mode=0o700)
        self.lock = threading.Lock()
        self.sessions = None
        self.closed = False

    def __exit__(self, *exc):
        self.closed = True
        return super().__exit__(*exc)

    @contextmanager
    def issue(self, factory, journal, address, slots):
        require(not self.closed and slots==self.slots, "Closed or mismatched interpreter")
        require(self.lock.acquire(blocking=False), "Concurrent interpreter lease")
        try:
            if self.sessions is None:
                self.sessions = self.enter_context(factory(self.root,environment=profile("lease",slots)))
            with self.sessions.issue(journal) as channel:
                def send(op,**fields):
                    require("meter-port" not in fields,"Only the lease owner may bind the meter")
                    if op!="seek":
                        return channel(op,**fields)
                    result = channel(op,**fields,**{"meter-port":address[1]})
                    scope = result.pop("trace-scope")
                    require(isinstance(scope,str) and re.fullmatch("[0-9a-f]{32}",scope),
                            "Invalid interpreter scope")
                    folder = self.root/"model-traces"/scope
                    require(folder.is_dir() and not folder.is_symlink(),"Missing trace scope")
                    (journal.path/"model-traces").symlink_to(os.path.relpath(folder,journal.path),
                                                           target_is_directory=True)
                    journal.event("goal","lease",scope=scope,opening=result["opening"])
                    return result
                yield send
        except BaseException:
            # Even a successful cancel cannot make an interrupted owner reusable.
            if self.sessions is not None:
                self.sessions.close()
            raise
        finally:
            self.lock.release()


@contextmanager
def session(factory, journal, address, slots, owner=None):
    """An explicit owner opts in. A single attempt keeps its original trace layout."""
    require(isinstance(address,(list,tuple)) and len(address)==2 and address[0]=="127.0.0.1"
            and type(address[1]) is int and 0<address[1]<65536 and address[1]!=18320,
            "Expected an owned loopback meter")
    require(type(slots) is int and 1<=slots<=4,"Invalid slot ceiling")
    if owner is not None:
        with owner.issue(factory,journal,address,slots) as send:
            yield send
    else:
        with factory(journal.path,environment=profile(address[1],slots)) as sessions, sessions.issue(journal) as send:
            yield send
