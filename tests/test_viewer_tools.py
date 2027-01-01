"""poses.py, build_model.py, cables.py, wire_ends.py and view/cable.js, without SolidCraft: a clean case and a planted fault for each.
Run: python3 tests/test_viewer_tools.py"""
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KIT / "make/tools"), str(KIT / "tools")]
import kit_python  # noqa: F401
import copy
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import numpy as np

AXIS = dict(zero=0, sign=1, deg_per_mm=1, start=0)
DESIGN = {"parts": {"Frame": {"box": [[200, 10, 10], [0, 40, 0]]},
                    "Head": {"box": [[20, 20, 20], [0, 0, 60]], "slide": {"1": [1, 0, 0], "2": [0, 0, 1]}},
                    "Beam": {"box": [[200, 6, 6], [0, 20, 60]], "slide": {"2": [0, 0, 1]}},
                    "Pulley": {"box": [[8, 8, 4], [0, 0, 0]], "turn": 1},
                    "Loom clip": {"box": [[6, 6, 6], [0, 40, 8]]}},
          "cables": {"Loom": {"start": [0, 40, 10], "leaves": [0, 0, 1], "end": [0, 0, 70], "arrives": [0, 0, 1], "length": 260, "radius": 3, "slide": {"1": [1, 0, 0], "2": [0, 0, 1]}}}}
JOB = {"name": "Loom", "by": "x", "joint": 1, "deg_per_mm": 1, "from": -40, "to": 40, "steps": 5, "by2": "z", "joint2": 2, "deg_per_mm2": 1, "from2": 0, "to2": 50, "steps2": 3,
       "rides": [], "start": [[0, 40, 10], [0, 0, 1]], "end": [0, 0, 70], "end_direction": [0, 0, 1], "start_moves": False, "length": 260, "radius": 3}
MACHINE = {"title": "Test", "credit": "nobody", "axes": {"x": {**AXIS, "dir": [1, 0, 0], "limits": [-40, 40]}, "z": {**AXIS, "dir": [0, 0, 1], "limits": [0, 50]}},
           "wires": {"are": "^Loom$", "gap": .5, "ends": [["^Loom$", "^Loom clip$", "^Head$"]]}}


# Same grid, ends, faults and 49 samples, at one-quarter scale. Tracing a
# 65 mm fake cable exercises the same paths without 260 mesh-plane cuts.
SCALE=.25
def small_cable(c):
    c=copy.deepcopy(c)
    for key in ('start','end'):c[key]=(np.array(c[key])*SCALE).tolist()
    for key in ('length','radius'):c[key]*=SCALE
    return c
for part in DESIGN['parts'].values():part['box']=(np.array(part['box'])*SCALE).tolist()
DESIGN['cables']={name:small_cable(c) for name,c in DESIGN['cables'].items()}
for key in ('from','to','from2','to2','length','radius'):JOB[key]*=SCALE
JOB['start'][0]=(np.array(JOB['start'][0])*SCALE).tolist();JOB['end']=(np.array(JOB['end'])*SCALE).tolist()
for axis in MACHINE['axes'].values():axis['limits']=(np.array(axis['limits'])*SCALE).tolist()


class ViewerTools(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def run_tool(self, name, *args):
        p = subprocess.run([sys.executable, str(KIT / "tools" / name), *map(str, args)], capture_output=True, text=True, cwd=self.d,
                           env={**os.environ, "OPENBLAS_NUM_THREADS":"1", "OMP_NUM_THREADS":"1", "SOLIDCRAFT_CLI": str(self.d / "cli")})
        return p.returncode, p.stdout + p.stderr

    def design(self, d=DESIGN):
        (self.d / "cli").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{KIT}/make/tools/fake_solidcraft.py" "$@"\n')
        (self.d / "cli").chmod(0o755)
        (self.d / "m.sc").write_text(json.dumps({**d, "log": str(self.d / "log")}))
        (self.d / "log").write_text("")
        return self.d / "m.sc"

    def poses(self, d=DESIGN):
        return self.run_tool("poses.py", self.design(d), self.d / "poses", "x=1:1.25,-10", "z=2:1.25,12.5")

    def test_poses(self):
        rc, out = self.poses()
        self.assertEqual(rc, 0, out)
        runs = (self.d / "log").read_text()
        rc, out = self.run_tool("poses.py", self.d / "m.sc", self.d / "poses", "x=1:1.25,-10", "z=2:1.25,12.5")
        self.assertEqual((rc, (self.d / "log").read_text()), (0, runs), "finished axes were asked again")
        rc, out = self.run_tool("poses.py", self.d / "m.sc", self.d / "poses", "x=7:1.25,-10")
        self.assertNotEqual(rc, 0)
        self.assertIn("moved nothing", out)
        named = copy.deepcopy(DESIGN)
        named["parts"]["Head"]["slide"] = {"X slide": [1, 0, 0]}
        rc, out = self.run_tool("poses.py", self.design(named), self.d / "poses", "x=X slide:1.25,-10")
        self.assertEqual(rc, 0, out)

    def model(self, machine=MACHINE, design=DESIGN, cables=True):
        self.assertEqual(self.poses(design)[0], 0)
        (self.d / "jobs.json").write_text(json.dumps([JOB]))
        (self.d / "machine.json").write_text(json.dumps(machine))
        if cables:
            rc, out = self.run_tool("cables.py", self.d / "m.sc", self.d / "jobs.json", self.d / "cables.json", "--fast")
            self.assertEqual(rc, 0, out)
        return self.run_tool("build_model.py", self.d / "poses", self.d / "machine.json", self.d / "out")

    def test_loom_bent_by_two_axes(self):
        rc, out = self.model()
        self.assertEqual(rc, 0, out)
        self.assertIn("1 bending cables, both ends, 3 places: all reach", out)
        c = json.loads((self.d / "out/motion.json").read_text())["cables"][0]
        self.assertEqual(np.shape(c["lines2"]), (3, 5, 49, 3))
        node = shutil.which("node")
        if node:                                                    # what the browser draws: its end is on the head wherever that stands
            js = f'import {{line}} from "{(KIT / "view/cable.js").as_uri()}"; const c={json.dumps(c)}; console.log(JSON.stringify([[-10,0],[10,12.5],[5,6.25],[99,99]].map(([x,z])=>line(c,{{x,z}}).at(-1))))'
            p = subprocess.run([node, "--input-type=module", "-e", js], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr)
            np.testing.assert_allclose(json.loads(p.stdout), [[-10, 0, 17.5], [10, 0, 30], [5, 0, 23.75], [10, 0, 30]], atol=.02)
        bad = copy.deepcopy(MACHINE)
        bad["wires"]["ends"] = [["^Loom$", "^Loom clip$", "^Beam$"]]
        rc, out = self.model(bad)
        self.assertNotEqual(rc, 0)
        self.assertRegex(out, r"REFUSED[^$]*Loom: its end at .* mm from Beam")

    def test_cables_slow_way_and_wrong_length(self):
        self.design()
        job = {**JOB, "steps": 2, "steps2": 2}
        (self.d / "jobs.json").write_text(json.dumps([job]))
        rc, out = self.run_tool("cables.py", self.d / "m.sc", self.d / "jobs.json", self.d / "cables.json")
        self.assertEqual(rc, 0, out)
        n = (self.d / "log").read_text()
        self.assertEqual(self.run_tool("cables.py", self.d / "m.sc", self.d / "jobs.json", self.d / "cables.json")[0], 0)
        self.assertEqual((self.d / "log").read_text(), n, "finished rows were asked again")
        (self.d / "jobs.json").write_text(json.dumps([{**job, "length": 50}]))
        rc, out = self.run_tool("cables.py", self.d / "m.sc", self.d / "jobs.json", self.d / "cables.json", "--fast")
        self.assertNotEqual(rc, 0, out)

    def test_axis_that_moves_nothing(self):
        self.assertEqual(self.poses()[0], 0)
        m = copy.deepcopy(MACHINE)
        del m["wires"]
        m["axes"]["y"] = {**AXIS, "dir": [0, 1, 0], "limits": [0, 10]}
        rc, out = self.model(m, cables=False)
        self.assertNotEqual(rc, 0)
        self.assertIn("no part moves with y", out)

    def test_motion_rule_that_differs_from_CAD_is_refused(self):
        m=copy.deepcopy(MACHINE);del m["wires"]
        m["rides"]={"Head":["x"]}  # its real Z movement would be lost
        rc,out=self.model(m,cables=False)
        self.assertNotEqual(rc,0,out)
        self.assertIn("motion differs from CAD",out)
        self.assertFalse((self.d/"out/model.glb.gz").exists())

    def test_leads_end_in_a_loom_and_a_named_terminal(self):
        d = copy.deepcopy(DESIGN)
        # a lead from the loom's mouth to one lug of a switch: 2 x 2 mm square bars will do for boxes, so the lead is a round tube
        d["parts"]["Switch"] = {"box": [[10, 6, 6], [40, 40, 30]]}
        d["parts"]["Switch lug closed"] = {"box": [[1, 1, 3], [36, 40, 25.5]]}
        d["parts"]["Switch lug open"] = {"box": [[1, 1, 3], [44, 40, 25.5]]}
        d["cables"]["Lead 1, white"] = {"start": [0, 40, 10], "leaves": [0, 0, -1], "end": [36, 40, 24], "arrives": [0, 0, -1], "length": 70, "radius": .6, "slide": {}}
        for name in ('Switch','Switch lug closed','Switch lug open'):
            d['parts'][name]['box']=(np.array(d['parts'][name]['box'])*SCALE).tolist()
        d['cables']['Lead 1, white']=small_cable(d['cables']['Lead 1, white'])
        # The cut end lies inside the jacket; the lead crosses its flat mouth.
        d['cables']['Lead 1, white']['start'][2]=DESIGN['cables']['Loom']['start'][2]+2.2
        m = copy.deepcopy(MACHINE)
        m["wires"] = {"are": "^(Loom|Lead.*)$", "gap": .5, "ends": [["^Loom$", "^Lead 1", "^Head$"], ["^Lead 1", "^Loom$", "^Switch lug closed$"]]}
        rc, out = self.model(m, d)
        self.assertEqual(rc, 0, out)
        m["wires"]["ends"][1][2] = "^Switch lug open$"            # the right part, the wrong terminal
        rc, out = self.model(m, d)
        self.assertNotEqual(rc, 0)
        self.assertRegex(out, r"Lead 1, white: its end .* from Switch lug open")
        m["wires"]["ends"][1] = ["^Lead 1", "^Loom$", "^Switch"]    # a loose rule lets any lug pass; the table of wire ends does not
        self.assertEqual(self.model(m, d)[0], 0)
        table = "wire,mate\nLoom,Loom clip\nLoom,Head\n\"Lead 1, white\",Loom\n\"Lead 1, white\",Switch/Switch lug "
        for lug, want in (("closed", 0), ("open", 1)):
            (self.d / "ends.csv").write_text(table + lug + "\n")
            rc, out = self.run_tool("wire_ends.py", self.d / "out", self.d / "machine.json", "--table", self.d / "ends.csv")
            self.assertEqual(rc, want, out)
        self.assertIn("mm from Switch/Switch lug open, which the table says", out)
        # Planted F57: an end at the flat mouth still has zero surface gap,
        # but none of its last 2 mm lies inside the loom.
        bad_design=copy.deepcopy(d)
        bad_design['cables']['Lead 1, white']['start'][2]=DESIGN['cables']['Loom']['start'][2]
        m['wires']['ends'][1]=['^Lead 1','^Loom$','^Switch lug closed$']
        rc,out=self.model(m,bad_design)
        self.assertNotEqual(rc,0,out)
        self.assertIn('Loom',out)



if __name__ == "__main__":
    unittest.main()
