"""Private, read-only replay of matched author choices and fallback behavior."""
import argparse
from hashlib import sha256
from itertools import permutations
import os
from pathlib import Path

from audit_author_context import ARMS, LIMIT, audit, program, q, require
from journal_replay import trace, document, ms


def known_attempt(digest):
    """Recognize canonical fixed alternatives. No model text enters the page."""
    workers=("left","right","tool","late")
    for size in range(1,len(workers)+1):
        for names in permutations(workers,size):
            args=" ".join(f'"{r}"' for r in names)
            for width in range(1,size+1):
                source=f'(define plan (plan:attempt {width} (data:vector {args})))'
                # Recognize the one-line form and the same expression on an indented line.
                variants=(source,source.replace("plan (plan:","plan\n  (plan:"))
                if any(sha256(text.encode()).hexdigest()==digest for text in variants):
                    return dict(width=width,workers=list(names))
    return None


def mark_review(events,row):
    req,= [i for i,e in enumerate(events) if e.get("consult") and e["t"]==ms(row["request"])]
    ctx,= [e for e in events if e["k"]=="context" and e.get("request")==req]
    reply,= [e for e in events if e["k"] in ("model_reply","retired","ignored")
             and e.get("request")==req]
    require(ctx["tokens"]==row["prompt"] and ctx["t"]==ms(row["context"]) and
            len(ctx["evidence"])==1 and events[ctx["evidence"][0]].get("refutedBy") is not None
            and reply["t"]==ms(row["response"]),"Unmatched author context")
    ctx.update(reviewInput=True)
    reply.update(reviewReply=row["action"])
    orders=[e for e in events[req:] if e["k"]=="order"]
    revisions=[e for e in orders if e["r"]=="architect"]
    grants=[e for e in orders if e["granted"]]
    require([e["t"] for e in events if e["k"]=="verified"]==
            ([ms(row["proof"])] if row["verified"] else []),"Wrong dispatch or proof")
    if row["admitted"]:
        revision,=revisions
        require(revision["status"]=="scheduled" and "intent" in revision and
                events[revision["intent"]]["action"]=="revise","Unlinked adoption")
        revision["choice"]="revision"
        attempt=known_attempt(row["sourceDigest"])
        if attempt:
            revision["attempt"]=attempt
    elif grants and row["action"] not in ("retired","ignored"):
        grants[0]["choice"]="incumbent"
    return [e["granted"] for e in grants]


def arm(path,row,other):
    name=row["arm"]
    view=trace(path,scripts=(program(name),),scripted=True)
    require(mark_review(view["events"],row)==row["groups"],"Wrong author dispatch")
    delta=round(1000*(other["wall"]-row["wall"])) if row["patch"] and row["patch"]==other["patch"] else None
    case=row["case"]
    profile=dict(mode=name,case=case,prompt=row["prompt"],reasoning=row["reasoning"],
                 held=ms(row["inference"]),difference=delta,grants=row["grants"],
                 gap=ms(row["feedbackToGrant"]) if row["groups"] else None)
    label=q.CASES[case-1][0]+" · "+("Compact review" if name=="compact" else "Full review")
    return dict(view,pair=2*case-1+ARMS.index(name),label=label,fixture=False,calls=row["calls"],
                used=row["tokens"],wall=ms(row["wall"]),passed=row["verified"],
                proof=ms(row["proof"]) if row["verified"] else None,outputLimit=LIMIT.output,
                authorReview=profile)


def render(root):
    data=audit(root)
    return document([arm(root/str(pair[name]["case"])/name,pair[name],pair[ARMS[1-i]])
                     for pair in data["pairs"] for i,name in enumerate(ARMS)])


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("out",type=Path)
    opts=parser.parse_args()
    opts.out.write_text(render(opts.root))
