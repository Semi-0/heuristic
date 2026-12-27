"""Private planner decision replay, including the earlier fixed skip reference."""
import argparse
import os
from pathlib import Path
from audit_review_decision import ARMS, LIMIT, audit, load, program, q, require, trace
from journal_replay import document, ms
from render_author_context import known_attempt
from render_live_review import arm as reference


LABELS={"history":"With prior timings","blind":"Without prior timings","skip":"Earlier fixed plan"}


def arm(path,row):
    name=row["arm"]
    case=row["case"]
    view=trace(path,scripts=(program(load(path/"measurements.json")),),scripted=True)
    events=view["events"]
    grants=[e for e in events if e["k"]=="order" and e["granted"]]
    require([e["granted"] for e in grants]==row["groups"] and
            [e["t"] for e in events if e["k"]=="verified"]==
            ([ms(row["proof"])] if row["verified"] else []),"Different grants or proof")
    for n,(reply,cost) in enumerate(zip(row["replies"],row["calls"],strict=True)):
        idx,=[j for j,e in enumerate(events) if e.get("consult") and e["t"]==ms(reply["request"])]
        ctx,=[e for e in events if e["k"]=="context" and e.get("request")==idx]
        end,=[e for e in events if e["k"] in ("model_reply","retired","ignored")
              and e.get("request")==idx]
        require(ctx["tokens"]==cost["prompt"] and len(ctx["evidence"])==1 and
                events[ctx["evidence"][0]].get("refutedBy") is not None
                and end["t"]==ms(reply["response"]),"Unmatched planner input or response")
        ctx.update(reviewInput=True,decisionInput=n+1)
        end.update(reviewReply=reply["action"],reasoning=cost["reasoning"],held=ms(cost["reservedSeconds"]))
        if reply.get("signal") in ("skip","wait","during"):
            end["reviewSignal"]=reply["signal"]
        orders=[e for e in events[idx:] if e["k"]=="order"]
        if reply["admitted"]:
            revision=next(e for e in orders if e["r"]=="architect")
            require(revision["status"]=="scheduled" and events[revision["intent"]]["action"]=="revise",
                    "Unlinked revision")
            revision.update(choice="revision",attempt=known_attempt(reply["sourceDigest"]))
        elif n==0 and len(grants)>3:
            grants[3]["choice"]="incumbent"
    profile=dict(mode=name,case=case,comparison=LABELS[name],decision=ms(row["decision"]),
                 gap=ms(row["feedbackToGrant"]) if row["feedbackToGrant"] is not None else None,
                 grants=row["grants"],held=ms(row["inference"]))
    return dict(view,pair=3*(case-1)+1+ARMS.index(name),label=q.CASES[case-1][0]+" · "+LABELS[name],
                fixture=False,calls=len(row["calls"]),used=row["tokens"],wall=ms(row["wall"]),
                passed=row["verified"],proof=ms(row["proof"]) if row["verified"] else None,
                outputLimit=LIMIT.output,authorReview=profile)


def render(root,archive):
    views=[]
    for group in audit(root,archive)["trials"]:
        case=str(group["skip"]["case"])
        views.extend(arm(root/case/name,group[name]) for name in ARMS)
        prior=reference(archive/case/"skip",group["skip"])
        prior["authorReview"]["comparison"]=LABELS["skip"]
        prior["label"]=q.CASES[int(case)-1][0]+" · "+LABELS["skip"]
        views.append(prior)
    return document(views)


if __name__=="__main__":
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("archive",type=Path)
    parser.add_argument("out",type=Path)
    opts=parser.parse_args()
    opts.out.write_text(render(opts.root,opts.archive))
