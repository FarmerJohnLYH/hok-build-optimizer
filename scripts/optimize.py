#!/usr/bin/env python3
"""Exhaustive distinct-candidate optimizer, extensible by a trusted local hero model."""
import argparse, bisect, importlib.util, itertools, json, math, pathlib, sys, time
from collections import Counter

def load_model(path,data):
    spec=importlib.util.spec_from_file_location("hero_model",path)
    if spec is None or spec.loader is None: raise ValueError("bad local model")
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    if hasattr(module,"prepare"): module.prepare(data)
    return module

def merged(base,items):
    s=dict(base)
    for i in items:
        for k,v in i["stats"].items(): s[k]=s.get(k,0)+v
    return s

def legal(items, c):
    if len(items)!=c["slots"] or sum(i["kind"]=="boots" for i in items)!=c["boots"]: return False
    if sum(i["price"] for i in items)>c["budget"]: return False
    names=Counter(i["name"] for i in items)
    groups=Counter(i.get("exclusive_group") for i in items if i.get("exclusive_group"))
    return all(names[i["name"]] <= i.get("max_copies",1) for i in items) and all(v<=1 for v in groups.values())

def enumerate_builds(items,c):
    boots=[i for i in items if i["kind"]=="boots"]
    gear=[i for i in items if i["kind"]!="boots"]
    gear_select=itertools.combinations_with_replacement if any(i.get("max_copies",1)>1 for i in gear) else itertools.combinations
    for g in gear_select(gear,c["slots"]-c["boots"]):
        # Cheap early pruning before boot enumeration.
        if sum(i["price"] for i in g)>c["budget"]: continue
        if len({i["name"] for i in g})<len(g) and not all(g.count(i)<=i.get("max_copies",1) for i in g): continue
        gs=[i.get("exclusive_group") for i in g if i.get("exclusive_group")]
        if len(gs)!=len(set(gs)): continue
        for b in itertools.combinations(boots,c["boots"]):
            rows=b+g
            if sum(i["price"] for i in rows)>c["budget"]: continue
            if any(i.get("exclusive_group") for i in b) and not legal(rows,c): continue
            yield rows

def add_frontier(front, keys, row):
    # Ascending damage, strictly descending survivability. Preserve a single equal point.
    d,s=row[0],row[1]
    idx=bisect.bisect_left(keys,d)
    if idx<len(front) and front[idx][1]>=s: return
    if idx<len(front) and keys[idx]==d:
        del keys[idx]; del front[idx]
    first=idx
    while first>0 and front[first-1][1]<=s: first-=1
    front[first:idx]=[row]; keys[first:idx]=[d]

def optimize(data,model,constraints):
    frontier=[]; keys=[]; count=0; start=time.perf_counter()
    for rows in enumerate_builds(data["items"],constraints):
        names=tuple(i["name"] for i in rows); stats=merged(data["base"],rows)
        d,s=model.score(stats,frozenset(names))
        if not all(math.isfinite(v) and v>=0 for v in (d,s)): raise ValueError(f"nonfinite/negative score: {names}")
        count+=1; add_frontier(frontier,keys,(d,s,names))
    if not frontier: raise ValueError("No legal builds")
    mxD=max(r[0] for r in frontier); mxS=max(r[1] for r in frontier)
    if mxD<=0 or mxS<=0: raise ValueError("Objective has no positive score")
    def key(r): return (min(r[0]/mxD,r[1]/mxS),r[0]*r[1]/(mxD*mxS))
    lookup={i["name"]:i for i in data["items"]}
    def describe(row):
        d,s,names=row; rows=[lookup[n] for n in names]; stats=merged(data["base"],rows)
        out={"items":names,"price":sum(i["price"] for i in rows),"damage":d,"survivability":s,"damage_norm":d/mxD,"survival_norm":s/mxS,"balance":key(row)[0],"stats":stats}
        if hasattr(model,"detail"): out["detail"]=model.detail(stats,frozenset(names))
        return out
    return {"constraints":constraints,"enumerated":count,"candidate_count":len(data["items"]),"elapsed_seconds":time.perf_counter()-start,"max_damage":describe(max(frontier,key=lambda r:r[0])),"max_survival":describe(max(frontier,key=lambda r:r[1])),"balanced":describe(max(frontier,key=key)),"pareto":[describe(r) for r in frontier]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",required=True); p.add_argument("--model",required=True); p.add_argument("--out")
    p.add_argument("--allow-provisional",action="store_true")
    p.add_argument("--slots",type=int,default=6); p.add_argument("--boots",type=int,default=1); p.add_argument("--budget",type=int,default=12000)
    p.add_argument("--evaluate",help="Comma-separated equipment names for a baseline or current SOTA build")
    args=p.parse_args(); data=json.loads(pathlib.Path(args.data).read_text(encoding="utf-8"))
    if data.get("status")!="verified" and not args.allow_provisional: p.error("Data must be verified, or explicitly opt in to --allow-provisional")
    if not data.get("version") or not data.get("as_of") or not data.get("source_notes"): p.error("Missing version/provenance")
    if not 0<=args.boots<=args.slots or args.slots<=0 or args.budget<=0: p.error("invalid constraints")
    if len({i["name"] for i in data["items"]})!=len(data["items"]): p.error("duplicate item definitions")
    model=load_model(args.model,data); constraints={"slots":args.slots,"boots":args.boots,"budget":args.budget}
    if args.evaluate:
        lookup={i["name"]:i for i in data["items"]}; names=[n.strip() for n in args.evaluate.replace("，",",").split(",")]
        rows=[lookup[n.strip()] for n in names]; stats=merged(data["base"],rows)
        if not legal(rows,constraints): p.error("Baseline fails constraints")
        d,s=model.score(stats,frozenset(names))
        result={"items":names,"price":sum(i["price"] for i in rows),"damage":d,"survivability":s,"stats":stats}
        if hasattr(model,"detail"): result["detail"]=model.detail(stats,frozenset(names))
    else: result=optimize(data,model,constraints)
    result.update(version=data["version"],data_as_of=data["as_of"],data_status=data["status"],source_notes=data["source_notes"])
    output=json.dumps(result,ensure_ascii=False,indent=2)
    if args.out: pathlib.Path(args.out).write_text(output+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="pareto"},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
