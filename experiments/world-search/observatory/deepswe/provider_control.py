"""Opt-in local Flash protocol diagnostic. No task dataset, evaluator or retry loop."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import http.client
import json
import os
from pathlib import Path
import re
import secrets
import sys
import time
from unittest.mock import patch
import uuid

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from inference import PATH, encode
from meter import MODEL, TEMPLATE, Limits, require
from supervision import ClientMeter, Supervisor, channel
from supply import Supply

LIMITS = Limits(tokens=131072, calls=2)
SECONDS = 7200
PORT = 18320
TASK = ("Report only the single lowercase code word after 'Decision' in the latest unsuccessful "
        "shell observation, ignoring successful commands. If no such diagnostic is present, answer unknown.")
NATIVE = ("Use the shell tool once to run exactly cat /app/marker. Reply with only the word printed. "
          "Do not use any other tool or command and do not edit anything.")


def health():
    def get(path):
        with closing(http.client.HTTPConnection("127.0.0.1",PORT,timeout=5)) as conn:
            conn.request("GET",path)
            with conn.getresponse() as r:
                require(r.status==200,"Local engine unavailable")
                return r.read()
    get("/health")
    model, = json.loads(get("/v1/models"))["data"]
    require(model["id"]==MODEL and model["max_model_len"]==LIMITS.context,"Unexpected model")
    metrics = get("/metrics").decode()
    def total(name):
        values = re.findall(r"^vllm:"+name+r'\{[^\n]*\} ([0-9.]+)$',metrics,re.M)
        require(values,"Missing provider counter")
        return sum(map(float,values))
    busy = total("num_requests_running")+total("num_requests_waiting")
    require(busy==0,"Local provider in use")
    return dict(model=MODEL, context=LIMITS.context, busy=busy, finished=total("request_success_total"))


def save(path, value):
    with path.open("x") as out:
        json.dump(value,out,indent=2)


def cancel(root,meter,deadline):
    """Stop the consumer after headers. The supervisor must drain to actual usage."""
    uid = str(uuid.uuid4())
    body = dict(model=MODEL,stream=True,temperature=1.0,stream_options=dict(include_usage=True),
                max_tokens=LIMITS.output,chat_template_kwargs=TEMPLATE,
                messages=[dict(role="user",content="List the integers from one to twenty in words.")])
    with closing(http.client.HTTPConnection(*meter.address,timeout=deadline-time.time())) as conn:
        conn.request("POST",PATH,encode(body),{"Content-Type":"application/json","X-Request-Id":uid})
        with conn.getresponse() as r:
            require(r.status==200, "Missing provider headers")
            before = meter.status()
            meter.stop()
            after = meter.status()
    save(root/"cancel.json",dict(id=uid,before=before,after=after))
    return dict(cancelled=after["active"]==before["active"]==1 and
                before["held"]==after["held"]>0 and after["closed"])


def ddb(root,meter,deadline):
    def diagnostic(observation,ask,retract):
        fresh = "key"+secrets.token_hex(4)
        observation("first","Decision prior",7)
        observation("noise","Successful packaging",0)
        first,_ = ask()
        require(first["author"] and first["observed"]==["first"],"No author request")
        observation("second","Decision "+fresh,9)
        observation("later","Successful build",0)
        final,text = ask()
        retained = final["review"]=="retain" and final["version"]==1 and final["ids"]==["second"]
        return dict(retained=retained,correct=text.strip()==fresh and not final["author"])
    return ranking_session(root,meter,deadline,diagnostic)


def ranking_session(root,meter,deadline,scenario):
    """Run a bounded public observation stream through the ordinary counted solve port."""
    from metered_bridge import session
    sys.path.insert(0,str(HERE.parent/"flash"))
    with patch.dict(os.environ,OBS_ALLOCATION_DIR=str(root)):
        from test_port import a, LIBRARY, SolveSession
        from turn_control import open_scope
    log = a.solve.Journal(root)
    roles = ["writer","peer"]
    source = (HERE/"writer.lain").read_text()
    with patch.dict(os.environ,OBS_VIEW_TRACE=str(root/"replay")), \
         session(a.solve.BridgeSessions,log,meter.address,LIMITS.slots) as send:
        ticket = open_scope(send)
        port = SolveSession(send,root,log.event,roles,meter.limits.calls,source,LIBRARY,counted=True)
        def observation(key,text,exit_code):
            port.remember(key,"shell","diagnostic",text+" x"*950,roles,exit_code=exit_code)
            log.event("writer","observation",ref=key,exit=exit_code,text=text)
        def ask():
            board = meter.observe(dict(roster=dict(authors=["writer"],goals=["diagnostic"],
                                                  done=[],repair=[]),capacity=4,green=0,
                                       refutations=0,rejected=0,revisions=0,admitted=0,truncated=0,seconds=0))
            port.order(roles,board)
            require(list(port.pending)==["writer"],"Wrong diagnostic grant")
            uid = log.event("writer","model_request",lease=port.pending["writer"])
            projection = port.start_turn("writer",uid,int(deadline*1000),subject="diagnostic",
                protocol="Return only the code word.",before=[dict(role="user",content=TASK)],
                limit=13888,feedback="observed",updates=[dict(role="user",content=f"Turns left {port.remaining}")])
            require(projection["status"]=="ready","No measured turn")
            while time.time()<deadline:
                rows = port.poll()["ready"]
                if rows:
                    item, = rows
                    require(item["status"]=="accepted" and item["id"]==uid,"Unexpected completion")
                    result = item["result"]
                    require(bool(item.get("author"))==projection["author"],"Changed role")
                    log.event("writer","receipt",request=uid,author=projection["author"],text=result["text"])
                    print("DDB",projection["review"],projection["ids"],projection["tokens"],
                          [t["status"] for t in projection.get("trials",[])],flush=True)
                    return projection,result["text"]
                time.sleep(.025)
            raise TimeoutError("No diagnostic reply")
        result = scenario(observation,ask,port.retract)
        if result["correct"]:
            port.verify(send("resume", ticket=ticket["ticket"],value=True))
        send("cancel")
        return dict(result,verified=port.closed)


def acp(root,meter,deadline):
    from acp_control import Autolith, relay_mounts
    from arm64 import IMAGE
    from fixture import INIT
    from workspaces import args, docker, limits, retire_container
    marker = "key"+secrets.token_hex(4)
    options = [opt for m in relay_mounts(meter.address) for opt in
               ("--mount",f"type=bind,src={m['source']},dst={m['target']},readonly")]
    cid = docker("run","--rm","--detach","--network=none","--pull=never",*args(8),
                 "--security-opt=no-new-privileges","--label=lain.workspace=acp-diagnostic",
                 *options,"--entrypoint=/usr/bin/sleep",IMAGE,str(SECONDS)).decode().strip()
    removed = False
    def retire(owned):
        nonlocal removed
        require(owned==cid,"Wrong diagnostic sandbox")
        if not removed:
            retire_container(owned)
            removed = True
            save(root/"removed.json",dict(id=cid))
    try:
        save(root/"workspace.json",dict(id=cid,limits=limits(cid,8),image=IMAGE,marker=marker))
        docker("exec",cid,"bash","-c",INIT+"\n"+Autolith.setup_script()+"\nprintf '%s\\n' "+marker+" >/app/marker")
        start = time.monotonic()
        def record(kind,fields):
            with (root/"events.jsonl").open("a") as out:
                out.write(json.dumps(dict(seconds=time.monotonic()-start,kind=kind,fields=fields))+"\n")
        with Autolith.session(cid,root/"acp.log",observe=record,retire=retire,output=LIMITS.output,
                              deadline=deadline) as (client,key,events):
            reply,text = client.rpc("session/prompt",sessionId=key,prompt=[dict(type="text",text=NATIVE)])
            save(root/"answer.json",dict(stop=reply.get("stopReason"),text=text))
        return dict(correct=text.strip()==marker,stop=reply.get("stopReason"))
    finally:
        retire(cid)


def exercise(root,store,name,run,*,limits=LIMITS,abortable=False):
    location = root/name
    location.mkdir(mode=0o700)
    route = "unix" if name=="acp" else "http"
    start = time.monotonic()
    deadline = time.time()+SECONDS
    with store.owner() as account, ThreadPoolExecutor(max_workers=1) as pool:
        require(account.snapshot()==dict(limit=limits.slots,outside=0,unresolved=0),"Outstanding work")
        save(location/"owner.json",dict(owner=account.token,route=route,deadline=deadline))
        service = Supervisor(store,location/"meter.jsonl",limits,route,PORT,start+SECONDS,
                             abortable=abortable)
        owner,remote = channel()
        pending = pool.submit(service.serve,owner)
        try:
            with ClientMeter.connect(remote.detach(),account) as meter:
                result = run(location,meter,deadline)
        finally:
            balance = pending.result()
            charges = store.charges(account.token)
            save(location/"balance.json",dict(balance=balance,charges=charges,elapsed=time.monotonic()-start))
        require(balance["closed"] and not any(balance[k] for k in ("active","held","unresolved","preparing"))
                and charges==dict(calls=balance["calls"],used=balance["used"],busy=0,held=0),
                "Unsettled local provider")
        save(location/"result.json",result)
        print(name, result, balance["calls"], balance["used"], round(time.monotonic()-start,3),flush=True)
        return result


def passed(results):
    return results==dict(cancel=dict(cancelled=True),
                         ddb=dict(retained=True,correct=True,verified=True),
                         acp=dict(correct=True,stop="end_turn"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local-diagnostic",required=True,type=Path,metavar="NEW_DIRECTORY")
    root = parser.parse_args().local_diagnostic
    require(not any(os.environ.get(key) for key in ("OBS_INFERENCE_PORT","OBS_FIXTURE_PORT")),
            "Do not mix provider routes")
    # Resolve the native adapter before the Flash bridge installs its
    # historical checkout on sys.path. Both contain a module named actors.
    from acp_control import Autolith
    from arm64 import IMAGE
    from workspaces import docker
    require(Autolith.name()=="lain-acp-control" and
            re.fullmatch(rb"sha256:[0-9a-f]{64}",docker("image","inspect","--format","{{.Id}}",IMAGE).strip()),
            "Missing native client or offline image")
    os.umask(0o077)
    root.mkdir(mode=0o700)
    save(root/"before.json",health())
    store = Supply.create(root/"supply",LIMITS.slots)
    results = {name:exercise(root,store,name,run)
               for name,run in [("cancel",cancel),("ddb",ddb),("acp",acp)]}
    save(root/"after.json",health())
    if not passed(results):
        raise SystemExit("Local diagnostic completed with an unsuccessful result. See each result.json.")


if __name__=="__main__":
    main()
