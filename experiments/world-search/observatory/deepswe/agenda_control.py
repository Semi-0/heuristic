"""Run one local scripted coordination control through the normal DDB endpoint.

Only disposable Git copies, fixed commands and file-based model replies.
No network, containers, campaign, real inference or official grading.
"""
import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from pilot import client
import task_adapter
from task_adapter import Journal, HOME, require
from meter import Limits
from swe import bridge_session
from workspaces import Workspaces, TOTAL
from retained import LogStore

HERE = Path(__file__).resolve().parent
GOAL = "Read the two measurements. Commit their product in result.txt."


def revision(*reports, repair=False):
    """Script the complete proposed source, including a conditional retraction."""
    def vector(ids):
        return "(data:vector " + " ".join(json.dumps(key) for key in ids) + ")"
    source = (HERE/"agenda_fixture.lain").read_text()
    after = reports if repair or "unit" not in reports else ("unit",)
    return source.replace("BEFORE",vector(reports)).replace("AFTER",vector(after))


def script():
    def reply(action,wait=None,**fields):
        return dict(text=json.dumps(dict(action=action,**fields)),wait=wait)
    return {
        "architect":[dict(text="",truncated=True),dict(text=revision())],
        "right":[reply("share",wait="late-started",command="measure-unit"),
                 reply("revise",source=revision("unit"))],
        "left":[reply("share",wait="right-revised",command="measure-value"),
                reply("revise",source=revision("value","unit")),
                reply("share",command="check-value"),
                reply("revise",source=revision("value","unit",repair=True))],
        "tool":[reply("inspect",command="commit-estimate"),reply("submit"),
                reply("submit"),reply("inspect",command="commit-product"),reply("submit")],
        "late":[reply("leave",wait="verified")]}


class Record(Journal):
    def event(self,role,kind,**fields):
        uid = super().event(role,kind,**fields)
        if kind=="order":
            d = fields["decision"]
            print("order",role,d["status"],[row["role"] for row in d.get("issued",[])],
                  round(fields["elapsed"],3),d.get("error",""),flush=True)
            if role=="right" and d["status"]=="scheduled":
                (self.path/"right-revised").touch()
        if kind=="verified":
            (self.path/"verified").touch()
        return uid


def git(folder,*args,data=None):
    return subprocess.run(["git","-c","core.hooksPath=/dev/null",*args],cwd=folder,
                          input=data,stdout=subprocess.PIPE,check=True,timeout=10).stdout


def repository(folder):
    folder.mkdir()
    git(folder,"init","-q","-b","main")
    git(folder,"config","user.name","Offline test")
    git(folder,"config","user.email","test@example.invalid")
    git(folder,"config","core.hooksPath","/dev/null")
    for filename,v in (("unit",7),("value",6)):
        (folder/filename).write_text(f"{v}\n")
    git(folder,"add","unit","value")
    git(folder,"commit","-qm","inputs")
    return git(folder,"rev-parse","HEAD").decode().strip()


class Local(Workspaces):
    """Keep normal snapshot, retention and promotion. Use fixed local tools."""
    def __init__(self,collector,base,roles,emit,*,check,**options):
        self.base,self.emit,self.check = base,emit,check
        self.ids,self.units = {HOME:collector},{HOME:TOTAL}
        self.logs = LogStore(0)
        self.closed,self.published,self.jobs = False,None,{}

    def split(self,plan,initialize):
        require(plan["roles"]==["left","right","tool","late"],"Unexpected fixture split")
        self.units[HOME] = 4
        for role in plan["roles"]:
            path = self.ids[HOME].parent/role
            shutil.copytree(self.ids[HOME],path)
            self.ids[role],self.units[role] = path,1
            self.emit(role,"opened")

    def launch(self,role,command):
        path = self.ids[role]
        require(role not in self.jobs,"Busy role")
        self.emit(role,"launched")
        if (role,command) in {("right","measure-unit"),("left","measure-value"),("left","check-value")}:
            field = command.split("-")[1]
            text = field+"="+(path/field).read_text().strip()
        elif role=="tool" and command in ("commit-estimate","commit-product"):
            result = 41 if command=="commit-estimate" else 42
            (path/"result.txt").write_text(f"{result}\n")
            git(path,"add","result.txt")
            git(path,"commit","-qm",command)
            text = "committed="+str(result)
        else:
            raise ValueError("No such fixture operation")
        self.jobs[role] = (0,text.encode(),b"")

    def receive(self,timeout):
        role,result = self.jobs.popitem()
        self.emit(role,"arrived",exit=result[0])
        return role,result

    def run(self,role,script,data=None):
        # Workspaces generates these trusted Git checks. No completion text
        # can become a shell command. launch above accepts only fixed labels.
        require(script.startswith(("git merge-base --is-ancestor ","git apply --check ",
                                   'test "$(git rev-parse HEAD)" = ')), "Unexpected Git operation")
        return subprocess.run(["/bin/bash","-euo","pipefail","-c",script],cwd=self.ids[role],
                              input=data,stdout=subprocess.PIPE,timeout=10,check=True).stdout

    def release(self,role):
        require(role!=HOME and role not in self.jobs,"Busy role")
        self.units.pop(role)
        self.ids.pop(role)
        self.emit(role,"released")

    def resize(self,role,units):
        self.units[role] = units
        require(sum(self.units.values())<=TOTAL,"Overflow")

    def __exit__(self,*args):
        self.logs.close()


def correct(work,role,candidate):
    # The synthetic verifier is stricter than the pilot's patch-application check.
    if not applies(work,role,candidate):
        return False
    return git(work.ids[role],"show",candidate.head+":result.txt")==b"42\n"


applies = task_adapter.exportable

def offline(root, *, environment):
    """The ordinary bridge, with a scripted transport and a character counter."""
    return fixture_bridge(root,environment=environment,transport="agenda_transport.clj")


@contextmanager
def fixture_bridge(root, *, environment, transport):
    require(transport in ("agenda_transport.clj","review_transport.clj","worker_transport.clj",
                          "arrival_transport.clj","withdraw_transport.clj"),
            "Unknown fixture transport")
    sources = HERE.parents[1]
    runtime = sources.parents[2]/"lain-embedded-cells"
    deps = ('{:aliases {:observatory {:extra-paths [' + json.dumps(str(sources)) + ' ' +
            json.dumps(str(sources.parents[1]/"src")) +
            '] :extra-deps {org.clojure/data.json {:mvn/version "2.5.2"} '
            'com.datomic/local {:mvn/version "1.0.301"}}}}}')
    # Match the production bridge. JVM performance file warnings on
    # stdout would otherwise corrupt the first JSON receipt.
    args = ["clojure","-J-Xmx768m","-J-XX:ActiveProcessorCount=1","-J-XX:-UsePerfData",
            "-Sdeps",deps,"-M:observatory",
            "-e","(do (intern (create-ns 'clj-uuid.node) '+v1-lsb+ (.getLeastSignificantBits (java.util.UUID/randomUUID))) nil)",
            str(HERE/transport),str(root)]
    env = dict(environment,OBS_ROOT=str(sources),LAIN_MODEL_TRACE_DIR=str(root/"traces"))
    with subprocess.Popen(args,cwd=runtime,stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                          text=True,encoding="utf-8",env=env) as jvm:
        def send(op,**fields):
            print(json.dumps(dict(op=op,**fields)),file=jvm.stdin,flush=True)
            line = jvm.stdout.readline()
            require(bool(line),"Fixture interpreter stopped")
            return json.loads(line)
        try:
            yield send
        finally:
            jvm.stdin.close()
            try:
                jvm.wait(timeout=15)
            except subprocess.TimeoutExpired:
                jvm.kill()
                jvm.wait()


def exercise(path, *, invalid=False, assembly="agenda", responses=script, workspaces=Local,
             create=repository, revisions=4, slots=4, seconds=None):
    path.mkdir(mode=0o700)
    log = Record(path)
    replies = responses()
    if invalid:
        replies = {"architect":[replies["architect"][0],dict(text="(define accepted 0)")]}
    (path/"replies.json").write_text(json.dumps(replies,indent=2))
    bound = Limits(calls=24,slots=slots,tokens=24*131072)
    # No provider, no real token costs. All call grants go through the Lain ledger.
    def observe(board):
        return dict(board,**{"calls-free":bound.calls-len(log.requests),
                    "tokens-held":0,"tokens-spent":0,"tokens-free":bound.tokens})
    meter = SimpleNamespace(limits=bound,supply=None,address=("127.0.0.1",1),observe=observe,
                            status=lambda:dict(active=0,held=0))
    owner = SimpleNamespace(meter=meter,channel=lambda channel:channel,record=lambda item:None,
                            deadline=time.monotonic()+300 if seconds is None else log.start+seconds,
                            check=lambda:None)
    agent = client("ddb",assembly=assembly)
    with tempfile.TemporaryDirectory() as work:
        repo = Path(work)/HOME
        base = create(repo)
        task = SimpleNamespace(base=base,goal=GOAL)
        with patch.object(bridge_session,"bridge",offline),patch.object(task_adapter,"Branches",workspaces), \
             patch.object(task_adapter,"exportable",correct):
            try:
                result = agent.run(task,log,owner,repo,None)
            except task_adapter.Unverified:
                if not invalid:
                    raise
                rows = list(map(json.loads,(path/"events.jsonl").read_text().splitlines()))
                require([e["role"] for e in rows if e["kind"]=="model_request"]==
                        ["architect","architect"] and
                        [e["decision"]["status"] for e in rows if e["kind"]=="order"]==
                        ["scheduled","invalid","scheduled","invalid","scheduled"] and
                        rows[-1]["kind"]=="unverified" and
                        not any(e["kind"] in ("intent","launched","verified","promoted") for e in rows),
                        "Unexpected work after invalid decisions")
                leases = list(map(json.loads,(path/"leases.jsonl").read_text().splitlines()))
                require(leases[-1]["idle"]==slots and not leases[-1]["busy"],"Outstanding lease")
                print("Two rejected decisions, zero solver starts, unverified, all slots idle")
                return
            require(not invalid,"Unexpected proof after two invalid decisions")
        submitted = git(repo,"diff","--binary",base,"HEAD")
        require(result.expected==sha256(submitted).hexdigest(),"Different promotion")
        (path/"model.patch").write_bytes(submitted)
        clean = Path(work)/"verifier"
        create(clean)
        git(clean,"apply","--index","-",data=submitted)
        product = int((clean/"unit").read_text())*int((clean/"value").read_text())
        require((clean/"result.txt").read_text()==f"{product}\n" and product==42 and
                git(clean,"diff","--cached","--name-only")==b"result.txt\n","Wrong result")
    require(result.details["support"]==3 and result.details["revisions"]==revisions,"Wrong proof or revisions")
    for row in map(json.loads,(path/"events.jsonl").read_text().splitlines()):
        if row["kind"]=="order":
            decision = row["decision"]
        if row["kind"]=="model_request":
            messages = json.loads((path/(row["id"]+".json")).read_text())
            header = json.loads(messages[2]["content"])
            snapshot = header.get("board",header)["allocation"]
            require(snapshot["capacity"]==slots and snapshot["idle_after"]==decision["idle"]
                    and snapshot["issued"]==[x["role"] for x in decision["issued"]]
                    and row["role"] in snapshot["issued"],"Missing grant feedback")
    record = dict(patch=result.expected,product=product,wall=time.monotonic()-log.start,
                  calls=len(log.requests),revisions=result.details["revisions"],support=result.details["support"])
    (path/"result.json").write_text(json.dumps(record,indent=2))
    print(record)


if __name__=="__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--invalid",action="store_true",help="Two rejected proposals, no solver grant")
    args = parser.parse_args()
    exercise(args.output.resolve(),invalid=args.invalid)
