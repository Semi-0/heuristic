"""Private comparison of proof, provider occupancy and three dispatch policies."""
import argparse
import os
from pathlib import Path
from audit_live_review import ARMS, LIMIT, audit, program, q, require, trace
from journal_replay import document, ms
from render_author_context import mark_review

LABELS={"during":"Work during review","wait":"Wait for review","skip":"Skip review"}


def arm(path,row):
    name=row["arm"]
    case=row["case"]
    view=trace(path,scripts=(program(name),),scripted=True)
    events=view["events"]
    grants=[e for e in events if e["k"]=="order" and e["granted"]]
    require([e["granted"] for e in grants]==row["groups"] and
            [e["t"] for e in events if e["k"]=="verified"]==
            ([ms(row["proof"])] if row["verified"] else []),"Different grants or proof")
    profile=dict(mode=name,case=case,comparison=LABELS[name],grants=row["grants"],
                 gap=ms(row["feedbackToGrant"]) if row["nextGrant"] is not None else None,
                 after=ms(row["drain"]) if row["verified"] else None)
    if name=="skip":
        require(not row["calls"] and not any(e.get("consult") for e in events),
                "Unexpected baseline invitation")
        grants[2]["skipped"]=True
    else:
        require(mark_review(events,row)==row["groups"][3:],"Review at wrong grant")
        profile.update(prompt=row["prompt"],held=ms(row["inference"]),reasoning=row["reasoning"])
        if name=="during":
            grants[2]["together"]=True
        if row["retiredByProof"]:
            proof,=[e for e in events if e["k"]=="verified"]
            reply,=[e for e in events if e.get("reviewReply")=="retired"]
            require(proof["t"]<=reply["t"] and not row["admitted"],"Invalid withdrawal")
            proof["withdrawReview"]=True
            reply.update(afterProof=ms(row["response"]-row["proof"]),cut=row["finish"]=="length")
    return dict(view,pair=len(ARMS)*(case-1)+1+ARMS.index(name),
                label=q.CASES[case-1][0]+" · "+LABELS[name],fixture=False,
                calls=row["calls"],used=row["tokens"],wall=ms(row["wall"]),passed=row["verified"],
                proof=ms(row["proof"]) if row["verified"] else None,outputLimit=LIMIT.output,
                authorReview=profile)


def render(root):
    data=audit(root)
    return document([arm(root/str(group[name]["case"])/name,group[name])
                     for group in data["trials"] for name in ARMS])


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("out",type=Path)
    opts=parser.parse_args()
    opts.out.write_text(render(opts.root))
