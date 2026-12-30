#!/usr/bin/env python3
"""Normalize cached source snapshots into a reviewable provisional catalog.
Never executes downloaded HTML/JS. Official patch changes require human/agent review.
"""
import argparse,json,pathlib,hashlib,datetime,re
from sync_sources import extract
def read(root,name,marker=None):
    p=root/(name+".raw")
    if not p.exists(): return None
    raw=p.read_bytes()
    return extract(raw,marker) if marker else json.loads(raw.decode("utf-8-sig"))
def clean_hero(h):
    return {"id":h.get("id"),"name":h.get("name"),"types":h.get("typeNames",h.get("types",[])),
            "lanes":h.get("lanes",[]),"skills":[{k:s.get(k) for k in ("name","cd","cost","consume","desc") if k in s} for s in h.get("skills",[])],
            "guide":h.get("guide",None),"base_stats":h.get("stats",None)}
def clean_item(i):
    return {k:i.get(k) for k in ("id","name","type","typeName","price","totalPrice","attrs","stats","statLines","desc","effects") if k in i}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--snapshots",required=True);p.add_argument("--out",required=True);args=p.parse_args()
    r=pathlib.Path(args.snapshots)
    atlas=read(r,"atlas","const DATA = ") or {}; sim=read(r,"simulator","window.WZRY_DATA = ") or {}
    if not atlas and not sim: p.error("No parseable atlas/simulator cache")
    files={}
    for k in ("atlas","simulator","official_heroes","official_items","latest_patch"):
        path=r/(k+".raw")
        if path.exists():files[k]={"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    # Preserve conflicts instead of letting an old or partial source overwrite useful data.
    heroes={}; items={}
    for label,source in (("atlas",atlas),("simulator",sim)):
        for h in source.get("heroes",[]):
            if h.get("id") is None: continue
            row=heroes.setdefault(str(h["id"]),{"id":h["id"],"name":h.get("name"),"variants":{}})
            row["variants"][label]=clean_hero(h)
        for i in source.get("equip",source.get("items",[])):
            if i.get("id") is None: continue
            row=items.setdefault(str(i["id"]),{"id":i["id"],"name":i.get("name"),"variants":{}})
            row["variants"][label]=clean_item(i)
    for key,src,entity,idkey,namekey in [("official_heroes","official_heroes",heroes,"ename","cname"),("official_items","official_items",items,"item_id","item_name")]:
        try: rows=read(r,src) or []
        except (ValueError,OSError): rows=[]
        for raw in rows:
            if not isinstance(raw,dict) or raw.get(idkey) is None: continue
            row=entity.setdefault(str(raw[idkey]),{"id":raw[idkey],"name":raw.get(namekey),"variants":{}})
            row["variants"][key]=raw
    # Guide endpoint varies by patch; keep raw structured result for the reviewer.
    for path in r.glob("guide_*.raw"):
        key=path.stem.removeprefix("guide_")
        if key not in heroes: continue
        try: heroes[key]["latest_guide_raw"]=json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError,ValueError): pass
    for path in r.glob("hero_*.raw"):
        key=path.stem.removeprefix("hero_")
        if key in heroes: heroes[key]["official_detail_cache"]={"file":path.name,"sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    missing=[h["name"] for h in heroes.values() if not any(v.get("skills") for v in h["variants"].values())]
    output={"status":"provisional","generated_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"source_snapshots":files,"hero_count":len(heroes),"item_count":len(items),"heroes_without_parsed_skills":missing,"heroes":list(heroes.values()),"items":list(items.values()),"next_step":"Check formal-server patch, validate latest official skill/equipment fields, resolve variant conflicts and gather current ranked builds. No automatic verified status."}
    pathlib.Path(args.out).write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in output.items() if k not in ("heroes","items")},ensure_ascii=False,indent=2))
if __name__=="__main__": main()
