#!/usr/bin/env python3
"""Fetch public source snapshots without executing page JavaScript or bypassing access controls."""
import argparse, concurrent.futures, datetime, hashlib, json, pathlib, urllib.request
from html.parser import HTMLParser

SOURCES = {
 "official_heroes":"https://pvp.qq.com/web201605/js/herolist.json",
 "official_items":"https://pvp.qq.com/web201605/js/item.json",
 "official_equip_pages":"https://wuji-1254960240.file.myqcloud.com/smoba_weapon/pages/p1.json",
 "atlas":"https://raw.githubusercontent.com/yzfly/wzry-atlas/main/index.html",
 "simulator":"https://raw.githubusercontent.com/Yuki6722/wzry-build-sim/main/wzry-build-sim/data/wzry-data.js",
}
def extract(raw, marker):
    content=raw.decode("utf-8-sig")
    start=content.index(marker)+len(marker)
    return json.JSONDecoder().raw_decode(content[start:].lstrip())[0]

def fetch(name,url,root,timeout):
    record={"name":name,"url":url,"retrieved_at":datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"HOK research data sync/1.0"})
        with urllib.request.urlopen(req,timeout=timeout) as f:
            raw=f.read(20_000_001)
            if len(raw)>20_000_000: raise ValueError("source exceeds 20MB")
        p=root/(name+".raw"); p.write_bytes(raw)
        record.update(sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),file=p.name,status="retrieved")
        return record,raw
    except Exception as e:
        record.update(status="unavailable",error=str(e))
        return record,None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",required=True); p.add_argument("--timeout",type=int,default=15)
    p.add_argument("--details",action="store_true",help="Also request each official hero detail and official guide")
    p.add_argument("--patch-url",help="Known latest official formal-server patch URL (record and cache only)")
    p.add_argument("--season",help="Explicitly researched season, not inferred")
    args=p.parse_args(); root=pathlib.Path(args.out); root.mkdir(parents=True,exist_ok=True)
    urls=dict(SOURCES)
    if args.patch_url: urls["latest_patch"]=args.patch_url
    records=[]; contents={}
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for rec,raw in ex.map(lambda t:fetch(*t,root,args.timeout),urls.items()):
            records.append(rec); contents[rec["name"]]=raw
    parsed={}
    for name,raw in contents.items():
        if raw is None: continue
        try:
            if name=="atlas": obj=extract(raw,"const DATA = ")
            elif name=="simulator": obj=extract(raw,"window.WZRY_DATA = ")
            elif name.startswith("official_"): obj=json.loads(raw.decode("utf-8-sig"))
            else: continue
            parsed[name]=obj
        except Exception as e: records.append({"name":name+"_parse","status":"unavailable","error":str(e)})
    counts={}
    for name,obj in parsed.items():
        if isinstance(obj,list): counts[name]=len(obj)
        elif isinstance(obj,dict):
            h=obj.get("heroes",[]); it=obj.get("items",obj.get("equip",[]))
            counts[name]={"heroes":len(h),"items":len(it),"skills":sum(len(x.get("skills",[])) for x in h),"missing_skills":[x.get("name") for x in h if not x.get("skills")],"meta":obj.get("meta",{})}
    if args.details and isinstance(parsed.get("official_heroes"),list):
        jobs=[]
        for h in parsed["official_heroes"]:
            id_=h.get("ename")
            if not str(id_).isdigit(): continue
            jobs.extend([(f"hero_{id_}",f"https://pvp.qq.com/web201605/herodetail/{id_}.shtml"),(f"guide_{id_}",f"https://app.ingame.qq.com/pvp_proxy/zlkdatasys/zsbd_herolist/{id_}.json")])
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for rec,_ in ex.map(lambda t:fetch(*t,root,args.timeout),jobs): records.append(rec)
    manifest={"season":args.season,"status":"unreviewed","counts":counts,"sources":records,"required_review":["Check latest formal-server date and recent hotfixes","Diff names/IDs and patch fields; verify actual skill and equipment values","Check newest hero/item exists and missing skill fields","Fetch contemporary SOTA usage/winrate sample if available","Do not mark verified automatically"]}
    (root/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps({"manifest":str(root/"manifest.json"),"counts":counts,"unavailable":[r["name"] for r in records if r["status"]=="unavailable"]},ensure_ascii=False,indent=2))
    return 0 if parsed else 2
if __name__=="__main__": raise SystemExit(main())
