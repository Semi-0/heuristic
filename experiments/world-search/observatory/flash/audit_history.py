"""Read stored receipts, traces and redacted replay. No OpenSession or provider calls."""
import argparse
import json
from pathlib import Path

from audit_feedback import read, require, rows


def audit(path, exported=None):
    events = rows(path/"events.jsonl")
    ledger = rows(path/"leases.jsonl")
    file, = path.glob("replay/*/*-context.jsonl")
    replay = rows(file)
    raw = file.read_text()
    html = (file.parent/"replay.html").read_text()
    bundle = json.loads(html.split('id="data">',1)[1].split("</script>",1)[0])
    if exported:
        for name,element in [("replay.html",'id="data">'),("current.html","id='snapshot'>")]:
            payload = (exported/name).read_text().split(element,1)[1].split("</script>",1)[0]
            require(json.loads(payload)==bundle, "Changed events in refreshed replay")
    require(bundle==[dict(name=file.name,events=replay)] and not any(s in raw for s in
            ["signed","writer","peer","private","Manifest","manifest","Decision","Build",
             "quarantine","inspect","Peer-only","prioritize","fresh","early"]), "Private or stale replay")
    for record in [ledger,replay]:
        require([e["seq"] for e in record]==list(range(len(record))) and
                record[-1]["action"]=="verified" and record[-1]["premise-count"]==2,
                "Incomplete proof trace")
    require(events[-1]["kind"]=="verified" and events[-1]["proof"]["premise-count"]==2 and
            ledger[-1]["sealed"] and ledger[-1]["idle"]==4 and ledger[-1]["remaining"]==0 and
            not ledger[-1]["busy"] and not ledger[-1]["draining"] and
            all(a["seconds"]<=b["seconds"] for a,b in zip(events,events[1:])), "Unsettled solve")

    def get(kind):
        return [e for e in events if e["kind"]==kind]

    def shown(action):
        return [e for e in replay if e["action"]==action]

    archive = get("archive")
    names = {e["receipt"]["id"]:f"E{i+1}" for i,e in enumerate(archive)}
    require(list(names)==["signed","manifest","early"]+[f"log{i}" for i in range(507)]+
            ["private","fresh","latest"] and len(archive)==513,"Changed inputs")
    for a,b in zip(archive,shown("remember"),strict=True):
        label = names[a["receipt"]["id"]]
        require(b["id"]==label and b["tokens"]==a["receipt"]["tokens"] and
                b["needs"]==(["E2"] if label in ("E3","E512") else []), "Support drift")
    issued = [r for e in ledger for r in e["issued"]]
    requests = get("model_request")
    require(len(issued)==len(requests)==3 and issued==[e["receipt"] for e in ledger if e["action"]=="accepted"]
            and issued==[[e["lease"][0],"W1"] for e in requests] and
            all(e["role"]==e["lease"][1]=="writer" for e in requests), "Wrong grant owner")
    back, = get("backjump")
    withdrawn, = shown("withdraw")
    require(back["previous"]!=back["ticket"] and withdrawn["ids"]==["E512"] and
            [e["receipt"] for e in get("retraction")]==[dict(withdrawn=["fresh"])] and
            get("receipt")[1]["seconds"]<back["seconds"]<get("retraction")[0]["seconds"]<
            requests[-1]["seconds"],"Recovery did not follow rejection")
    records = path/"model-traces"
    wires = {e["requestId"]:e for e in map(read,records.glob("*/*.request.json.gz"))}
    answers = {e["requestId"]:e for e in map(read,records.glob("*/*.response.json.gz"))}
    require(len(wires)==len(answers)==len({e["id"] for e in requests})==3 and
            len(list(records.glob("*/*.gz")))==6,"Missing provider traces")
    prompts = []
    decisions = ["(define prioritize (feed:combine feed:unsuccessful feed:all))","inspect","quarantine"]
    for i,(req,packet,event,r) in enumerate(zip(requests,get("context"),shown("compose"),get("receipt"),strict=True)):
        uid = req["id"]
        request,reply = wires[uid]["request"],answers[uid]["response"]
        p = packet["projection"]
        public = event["packet"]
        require(uid==packet["request"]==r["request"] and wires[uid]["call"]==answers[uid]["call"] and
                wires[uid]["atMs"]<=answers[uid]["atMs"] and request["temperature"]==1 and
                request["model"]=="qwen3.8-flash-next" and request["max_tokens"]==8192 and
                request["chat_template_kwargs"]==dict(enable_thinking=True,reasoning_effort="xhigh") and
                reply["finish-reason"]=="stop" and reply["usage"]["completion_tokens"]==1 and
                reply["text"]==r["text"]==decisions[i],"Different provider or answer")
        expected = ["signed","manifest"]+[[],["fresh"],["early"]][i]
        require(p["ids"]==expected and public["ids"]==[names[x] for x in expected] and
                p["status"]==public["status"]=="ready" and p["available"]==[510,512,512][i] and
                p["version"]==event["version"]==min(i,1) and p["author"]==event["author"]==(i==0)
                and p["review"]==event["review"]==["revise","retain","covered"][i] and
                p["observed"]==[["early"],["fresh"],["early"]][i] and
                event["observed"]==[names[x] for x in p["observed"]] and not p.get("error")
                and public["reserve"]==8192 and public["limit"]==9000 and
                public["tokens"]==p["tokens"]<=808, "Selection or budget drift")
        ms = [m["content"] for m in request["messages"]]
        task = "Read the manifest and return the decision from the latest visible failing diagnostic."
        if i==0 and "(define prioritize ...)" in ms[0]:
            task = "Write the Lain ranking rule for the missed evidence in the final record."
        require(len(ms)==6 and ms[1]==task
                and ms[2:5]==[f"Remaining {2-i}","Signature OK.","Manifest A."] and
                "Peer-only" not in str(ms) and "Build " not in str(ms), "Wrong message scope")
        if i==0:
            missed, = json.loads(ms[-1])["missed"]
            require("Revise your evidence ranking" in ms[0] and missed["exit"]==7 and
                    "Decision " not in str(ms), "Missing initial challenge")
        else:
            require(ms[0]=="Return one decision." and ms[-1]=="Decision "+decisions[i]+" Log."*244,
                    "Old or unsupported evidence used")
        prompts.append(p["tokens"])
    trials = shown("trial")
    private = [e["projection"]["trials"] for e in get("context")]
    require(len(trials)==2 and len(shown("offer"))==1 and list(map(len,private))==[0,2,0],
            "Unexpected number of trials")
    for t,original,state,n,old,new in zip(trials,private[1],["validate","retain"],[510,512],
                                         ["E510","E513"],["E3","E512"],strict=True):
        require(all(t[k]==original[k] for k in ("elapsed-ns","worker-ns","phase","status","parent","version","cursor"))
                and t["targets"]==[names[x] for x in original["targets"]], "Unmatched trial")
        for side in ("incumbent","candidate"):
            p = original[side]
            require(t[side]==dict({k:v for k,v in p.items() if k!="estimate"},ids=[names[x] for x in p["ids"]])
                    and not p.get("error"), "Changed ranking or fallback")
        require(t["status"]==state and t["cursor"]==n and t["targets"]==[new] and
                t["incumbent"]["ids"]==["E1","E2",old] and t["candidate"]["ids"]==["E1","E2",new] and
                all(t[k]["status"]=="ready" and t[k]["tokens"]<=808 and
                    t[k]["limit"]==9000 and t[k]["reserve"]==8192 for k in ("incumbent","candidate")),
                "Different support or target")

    def elapsed(kind):
        return sum(e["elapsed"] for e in get(kind))

    return dict(local_proof=events[-1]["seconds"],first_request=requests[0]["seconds"],
                runtime=elapsed("runtime"),archive=elapsed("archive"),allocation=elapsed("order"),
                dispatch=[e["elapsed"] for e in get("context")],prompt_tokens=prompts,
                trials=[t["elapsed-ns"]/1e9 for t in trials],workers=[t["worker-ns"]/1e9 for t in trials],
                replay_events=len(replay),observations=len(archive),calls=len(requests))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--exported",type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.root,args.exported),indent=2))
