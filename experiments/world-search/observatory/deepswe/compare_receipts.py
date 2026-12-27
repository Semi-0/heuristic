"""Compare audited live repairs with and without a first-receipt review."""
import json
from pathlib import Path
import sys
from compare_openings import compare, MARK, require


def render(root, earlier):
    page = compare(root/"current.html", earlier/"current.html")
    prefix, data = page.split(MARK)
    raw, tail = data.split("</script>",1)
    feed = json.loads(raw)
    timing = json.loads((root/"comparison.json").read_bytes())
    for arm, measurements, name in zip(feed["arms"],reversed(timing),
                                        ["First receipt", "Periodic review"],strict=True):
        arm["label"] = "Flash · "+name
        events = arm["events"]
        returns = [i for i,e in enumerate(events) if "dispatchResult" in e]
        require(len(returns)==len(measurements["receipts"]))
        for index, result in zip(returns, measurements["receipts"]):
            first = events[events[index]["dispatchResult"]]
            require(first["exit"]==result["exit"] and first["r"]==result["role"])
            expected = [round(hit["at"]*1000) for hit in result["planner"]]
            visible = [e["t"] for e in events if e["k"]=="context" and
                       e["r"]=="architect" and index in e["evidence"]]
            require(visible==expected)
        for item in measurements["retiredNotes"]:
            end, = [e for e in events if e["k"]=="retired" and e["r"]=="architect"
                    and e["t"]==round(item["at"]*1000)]
            end["unsentNote"] = item["to"]
        lag = receive = None
        if returns:
            result = measurements["receipts"][0]
            if result["planner"]:
                hit = result["planner"][0]
                receive = round(hit["at"]*1000)
                lag = round(hit["lag"]*1000)
        arm["supervised"].update(receiptLag=lag,received=receive,receipts=len(returns))
        require(round(measurements["wall"]*1000)==arm["wall"])
    for old,new in [
        ("show(who+' · Reply retired',t,", """show(who+(e.unsentNote?' · Note retired':' · Reply retired'),
          e.unsentNote?'Never delivered · '+t:t,"""),
        (" if(e.provider){", """ if(e.unsentNote){
   panel.append(element('p','Flash proposed a note to '+e.unsentNote.map(actor).join(', ')+
      '. The request was withdrawn. The note never entered the worker journal.'))
 }
 if(e.provider){"""),
        ("Two live Flash sessions on the same local repair. Select the opening budget to switch. Only the smaller opening uses private exit receipts. Each session is a single sample.",
         "Two live Flash sessions on the same local repair. The first receipt policy also changed the planner instructions and enabled interruption. One sample each."),
        ("['Worker context',s.worker==null?'None':time(s.worker),'First worker turn']",
         """['First exit to planner',s.receiptLag==null?(s.receipts?'No delivery':'No receipt'):time(s.receiptLag),
       s.received==null?'No matching context':'Context at '+time(s.received)]"""),
        ("   if(e.dispatchRecord)show", """   if(e.reviewNote!=null)show('Private note',t,'reported',prior)
   if(e.dispatchRecord)show"""),
        ("     const received=e.evidence.filter", """     const notes=e.evidence.filter(i=>seen[i].reviewNote!=null).map(i=>'sup-'+i)
     const received=e.evidence.filter"""),
        ("if(from.length||origin.length||tools.length||received.length)",
         "if(notes.length||from.length||origin.length||tools.length||received.length)"),
        ("show(who+(from.length?", "show(who+(notes.length?' · Note received':from.length?"),
        ("parents(prior,...from,...origin,...tools,...received)",
         "parents(prior,...from,...origin,...tools,...received,...notes)")]:
        require(tail.count(old)==1)
        tail = tail.replace(old,new)
    return prefix+MARK+json.dumps(feed,separators=(",",":")).replace("<",r"\u003c")+"</script>"+tail


if __name__=="__main__":
    root, earlier = map(Path,sys.argv[1:])
    page = render(root, earlier)
    with (root/"replay.html").open("x") as f:
        f.write(page)
