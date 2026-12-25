"""Read-only lexical observations from a pinned Git tree. No working tree reads."""
import hashlib
import json
import os
from pathlib import PurePosixPath
import re
import subprocess
import time

# Capture named references without interpreting any syntax in the report.
WORD=re.compile(r"[A-Za-z_]\w*")
REFERENCE=re.compile(r"""(?x)
    (?<!\w)([A-Za-z_]\w*) (?=\s*\()
    | (?<!\w)([A-Za-z]\w*_\w*[a-zA-Z]\w*)\b
    | \b([A-Z][a-z]+[A-Z]\w*)\b
    | [`'"]([A-Za-z_]\w*)[`'"]
    | \.([A-Za-z_]\w*)\b
""")
LOCATION=re.compile(r"""([\w./\\-]+\.\w+)(?:["'],\s*line\s+|:|\#L)(\d{1,8})\b""")
DECLARATION=re.compile(r"^\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_]\w*)")
TEST=re.compile(r"(?:^|/)(?:tests?|tests?_[^/]*|[^/]*_tests?)(?:/|\.)")


def digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=True,sort_keys=True,
                                      separators=(",",":")).encode()).hexdigest()


def anchors(statement,limits):
    names={}
    for m in REFERENCE.finditer(statement):
        name=m.group(m.lastindex)
        if len(name)>=limits["min-length"]:
            names[name]=None
            if len(names)>=limits["symbols"]:
                break
    frames=[(p.replace("\\","/"),int(n)) for p,n in LOCATION.findall(statement) if int(n)>0]
    return list(names),frames[:limits["frames"]]


def blobs(repo,base,limits):
    if not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}",base):
        raise ValueError("Invalid source revision")
    deadline=time.monotonic()+limits["timeout-ms"]/1000
    def git(*args,data=b""):
        return subprocess.run(["git","--no-replace-objects","--no-optional-locks","-C",str(repo),*args],
            env=dict(os.environ,GIT_NO_LAZY_FETCH="1",GIT_ALLOW_PROTOCOL=""),
            input=data,capture_output=True,check=True,timeout=max(0.001,deadline-time.monotonic())).stdout

    files=[]
    total=0
    limited=False
    for entry in git("ls-tree","-rlz","--full-tree",base).split(b"\0"):
        if not entry:
            continue
        header,raw=entry.split(b"\t",1)
        mode,kind,oid,size=header.split()
        if mode not in (b"100644",b"100755") or kind!=b"blob":
            continue
        path=raw.decode("utf8","replace")
        if PurePosixPath(path).suffix not in limits["extensions"]:
            continue
        size=int(size)
        if size>limits["blob-bytes"] or total+size>limits["bytes"] or len(files)>=limits["files"]:
            limited=True
            continue
        files.append((path,oid,size))
        total+=size

    stream=git("cat-file","--batch",data=b"".join(oid+b"\n" for _,oid,_ in files)) if files else b""
    def decode():
        offset=0
        for path,oid,size in files:
            first=stream.index(b"\n",offset)+1
            if stream[offset:first-1]!=b" ".join((oid,b"blob",str(size).encode())):
                raise ValueError("Unexpected source blob")
            block=stream[first:first+size]
            offset=first+size+1
            if len(block)!=size or stream[offset-1:offset]!=b"\n":
                raise ValueError("Short source blob")
            if b"\0" not in block:
                yield path,block
        if offset!=len(stream):
            raise ValueError("Unexpected source data")
    return decode(),dict(files=len(files),bytes=total,limited=limited)


def observe(repo,base,statement,limits):
    """Report each reference occurrence and its independent measurements."""
    result=dict(files=0,bytes=0,limited=False,entries=[])
    names,frames=anchors(statement,limits)
    if not names and not frames:
        return result
    try:
        files,metrics=blobs(repo,base,limits)
    except (OSError,subprocess.SubprocessError,ValueError):
        return dict(result,unavailable=True)
    words=set(WORD.findall(statement))
    patterns={name:re.compile(rb"\b"+name.encode()+rb"\b") for name in names}
    locations={}
    for path,line in frames:
        locations.setdefault(PurePosixPath(path).name,[]).append((path,line))
    matches={name:[] for name in names}
    explicit=[]
    for number,(path,block) in enumerate(files,1):
        spot=locations.get(PurePosixPath(path).name,[])
        direct={line for ref,line in spot if ref==path or ref.endswith("/"+path) or path.endswith("/"+ref)}
        offsets={}
        for name,pattern in patterns.items():
            hits=matches[name]
            if len(hits)>limits["occurrences"] or name.encode() not in block:
                continue
            end=pos=0
            line=1
            for hit in pattern.finditer(block):
                if hit.start()<end:
                    continue
                line+=block.count(b"\n",pos,hit.start())
                pos=hit.start()
                end=block.find(b"\n",pos)
                if end<0:
                    end=len(block)
                offsets.setdefault(line,[]).append(name)
                hits.append((number,line))
                if len(hits)>limits["occurrences"]:
                    break
        if direct or offsets:
            explicit.append((number,path,block,direct,offsets))

    records=[]
    suppressed={name for name,hits in matches.items() if len(hits)>limits["occurrences"]}
    for number,path,block,direct,offsets in explicit:
        valid={n for n,terms in offsets.items() if any(t not in suppressed for t in terms)}
        if not valid and not direct:
            continue
        lines=block.decode("utf8","replace").split("\n")
        for line in sorted(valid|direct):
            if line>len(lines):
                continue
            lo=max(0,line-1-limits["above"])
            hi=min(len(lines),line+limits["below"])
            text="\n".join(f"{n+1} {lines[n][:limits['line-chars']]}" for n in range(lo,hi))
            token_set=set(WORD.findall("\n".join(lines[lo:hi])))
            decl=DECLARATION.match(lines[line-1])
            body=json.dumps(dict(path=path,line=line,source=text),ensure_ascii=False)
            facts=dict(id=len(records)+1,file=number,test=bool(TEST.search(path)),frame=line in direct,
                       compound=any("_" in name or not name.islower() for name in offsets.get(line,[])),
                       definition=bool(decl and decl[1] in names),hits=len(token_set.intersection(names)),
                       overlap=len(token_set & words))
            records.append(dict(facts=facts,body=body))
    return dict(metrics,entries=records)


def receipt(base,statement,limits,data):
    return digest([base,statement,limits,data])


def excerpts(ids,entries):
    """Resolve each index in the selected order. No selection policy here."""
    if (not isinstance(ids,list) or any(type(i) is not int or not 1<=i<=len(entries)
                                       or entries[i-1]["facts"]["id"]!=i for i in ids)
            or len(ids)!=len(set(ids))):
        raise ValueError("Invalid source excerpt selection")
    return [entries[i-1]["body"] for i in ids]
