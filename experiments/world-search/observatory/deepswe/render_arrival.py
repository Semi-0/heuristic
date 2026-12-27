"""Private rendering of audited sessions. Only bounded projections enter the HTML."""
import argparse
from pathlib import Path
from audit_arrival import ARMS, LIMIT, load, program, q, require, trace
from journal_replay import ms, document


def arm(path, row, other):
    name=row["arm"]
    view=trace(path,scripts=(program(name),),scripted=True)
    by_id={i:e for i,e in enumerate(view["events"]) if e["k"]=="request"
           and e["r"] in ("tool","late")}
    for (i,e),turn in zip(by_id.items(),row["turns"],strict=True):
        require(e["r"]==turn["role"] and e["t"]==ms(turn["dispatch"]), "Call alignment")
        delivery,=[c for c in view["events"] if c.get("request")==i and c["k"]=="context"]
        delivery.update(measured=True)
        receipt,=[c for c in view["events"] if c.get("request")==i and c["k"]==turn["status"]]
        receipt.update(bill=dict(held=ms(turn["duration"]),used=turn["prompt"]+turn["completion"],
                                 reasoning=turn["reasoning"],cut=turn["finish"]=="length"))
    proof=ms(row["proof"]) if row["verified"] else None
    require([e["t"] for e in view["events"] if e["k"]=="verified"]==([proof] if proof else []),
            "Missing proof event")
    gap=ms(other["wall"])-ms(row["wall"]) if proof and other and other["verified"] else None
    study=dict(grants=row["grants"],fixtures=["architect","right"],overlap=ms(row["overlap"]),
               slotTime=ms(row["slots"]),difference=gap)
    case=row["case"]
    title=q.CASES[case-1][0]+" · "+("Review on rejection" if name=="event" else "Review at deadline")
    return dict(view,pair=2*case-1+ARMS.index(name),label=title,fixture=False,calls=row["calls"],
                used=row["tokens"],wall=ms(row["wall"]),proof=proof,passed=row["verified"],
                competition=study,outputLimit=LIMIT.output)


def render(root, data):
    components=[]
    for pair in data["pairs"]:
        for name in ARMS:
            if name in pair:
                row=pair[name]
                other=pair.get(ARMS[1-ARMS.index(name)])
                components.append(arm(root/str(row["case"])/name,row,other))
    return document(components)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("report",type=Path)
    parser.add_argument("out",type=Path)
    opts=parser.parse_args()
    data=load(opts.report)
    if "pairs" not in data:
        data={"pairs":[{data["arm"]:data}]}
    opts.out.write_text(render(opts.root,data))
