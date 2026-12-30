import unittest, math, json
from pathlib import Path
import optimize, fuhe, sync_sources
class Dummy:
    def score(self,s,n): return s.get("ad",0),s.get("hp",0)
class Tests(unittest.TestCase):
    def test_frontier_and_balance(self):
        rows=[{"name":n,"kind":"gear","price":10,"stats":{"ad":a,"hp":h}} for n,a,h in [("D",10,1),("S",1,10),("B",7,7),("bad",3,3)]]
        data={"base":{},"items":rows}
        r=optimize.optimize(data,Dummy(),{"boots":0,"slots":1,"budget":10})
        self.assertEqual(r["enumerated"],4)
        self.assertEqual(r["max_damage"]["items"],("D",))
        self.assertEqual(r["max_survival"]["items"],("S",))
        self.assertEqual(r["balanced"]["items"],("B",))
        self.assertEqual(len(r["pareto"]),3)
    def test_price_and_uniqueness(self):
        rows=[{"name":"A","kind":"gear","price":5,"stats":{},"max_copies":2},
              {"name":"B","kind":"gear","price":10,"stats":{},"exclusive_group":"unique"},
              {"name":"C","kind":"gear","price":10,"stats":{},"exclusive_group":"unique"}]
        combos=list(optimize.enumerate_builds(rows,{"slots":2,"boots":0,"budget":20}))
        self.assertEqual(len(combos),3)
    def test_extract(self):
        self.assertEqual(sync_sources.extract(b'const DATA = {"x":1}; do_not_execute();',"const DATA = "),{"x":1})
    def test_formula(self):
        self.assertAlmostEqual(fuhe.damage_factor(602),.5)
        self.assertEqual(fuhe.damage_factor(200,300,.3),1)
        d,s=fuhe.score({"ad":350,"hp":7000,"armor":350,"magicDef":170,"physPen":100},frozenset())
        self.assertTrue(d>0 and s>0 and math.isfinite(d+s))
    def test_pure_true_magic_shield(self):
        data={"base":dict(fuhe.BASE),"scenario":{"incoming_mix":[0,0,1]}}
        fuhe.prepare(data)
        try:
            st=dict(data["base"])
            self.assertAlmostEqual(fuhe.score(st,frozenset())[1],fuhe.score(st,frozenset({"魔女斗篷"}))[1])
        finally: fuhe.prepare({"base":dict(fuhe.BASE)})
    def test_evolution_exclusive(self):
        with self.assertRaises(ValueError):
            fuhe.prepare({"base":dict(fuhe.BASE),"scenario":{"tianheng_avg_flat_pen":50,"tianheng_extra_heal":100}})
        fuhe.prepare({"base":dict(fuhe.BASE)})
    def test_fixture(self):
        p=Path(__file__).resolve().parent.parent/"references"/"fuhe-s46.json"
        d=json.loads(p.read_text()); self.assertEqual(d["status"],"provisional")
        self.assertTrue(len(d["items"])>30)
if __name__=="__main__": unittest.main()
