"""Each mesh tool on a clean case, which it must pass, and with a planted fault, which it must find. Run: python3 make/tools/test_mesh_checks.py"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kit_python  # noqa: F401
import gzip
import json
import subprocess
import tempfile
import unittest

import numpy as np
import trimesh

TO_GLTF = np.array([[.001, 0, 0, 0], [0, 0, .001, 0], [0, -.001, 0, 0], [0, 0, 0, 1]])


def box(size, at):
    return trimesh.creation.box(size).apply_translation(at)


def rod(r, h, at):
    return trimesh.creation.cylinder(r, h, sections=48).apply_translation(at)


def save(path, bodies):
    """Bodies in CAD millimetres as the GLB SolidCraft would export; gives the node number of each name."""
    s = trimesh.Scene()
    for name, m in bodies.items():
        s.add_geometry(m.copy().apply_transform(TO_GLTF), node_name=name, geom_name=name)
    data = s.export(file_type="glb")
    Path(path).write_bytes(gzip.compress(data) if str(path).endswith(".gz") else data)
    n = int.from_bytes(data[12:16], "little")
    return {x["name"]: i for i, x in enumerate(json.loads(data[20:20+n])["nodes"]) if "mesh" in x}


def tool(name, *args, **env):
    import os
    p = subprocess.run([sys.executable, str(HERE / name), *map(str, args)], capture_output=True, text=True, env={**os.environ, **env})
    return p.returncode, p.stdout + p.stderr


class MeshChecks(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    # ---- overlap-check
    def overlap(self, *args, **design):
        import os
        if design:
            (self.d / "cli").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{HERE}/fake_solidcraft.py" "$@"\n')
            os.chmod(self.d / "cli", 0o755)
            (self.d / "m.sc").write_text(json.dumps({**design, "log": str(self.d / "log")}))
        return tool("overlap-check", self.d / "m.sc" if design else self.d / "m.glb", *args, SOLIDCRAFT_CLI=str(self.d / "cli"), CAD_WORK_DIR=str(self.d / "w"))

    def test_overlap_clean_and_planted(self):
        parts = {"Plate": {"box": [[40, 40, 4], [0, 0, 0]]}, "Post": {"box": [[6, 6, 20], [0, 0, 12]]}, "Far": {"box": [[5, 5, 5], [90, 0, 0]]}}
        rc, out = self.overlap(parts=parts)
        self.assertEqual((rc, out.splitlines()[-1]), (0, "answers: 0 overlap, 0 touching, 1 clear, 0 OPEN"), out)
        runs = (self.d / "log").read_text()
        self.assertEqual(self.overlap(parts=parts), (rc, out))
        self.assertEqual((self.d / "log").read_text(), runs, "a finished mesh was asked for again")
        parts["Post"]["box"][1] = [0, 0, 11]
        rc, out = self.overlap(parts=parts)
        self.assertEqual(rc, 0, out)
        self.assertRegex(out, r"overlap +36\.0  Plate \| Post  \[mesh\]")

    def test_overlap_of_a_body_no_mesh_can_tell(self):
        parts = {"Plate": {"box": [[40, 40, 4], [0, 0, 0]]}, "Post": {"box": [[6, 6, 20], [0, 0, 11]], "torn": [.01, .0025]}}
        rc, out = self.overlap(parts=parts)                       # breaks fine, works coarse
        self.assertRegex(out, r"overlap +36\.0  Plate \| Post  \[mesh\]")
        parts["Post"]["torn"].append(.04)
        rc, out = self.overlap(parts=parts, exact=[["Post", "Plate", 36.5]])
        self.assertRegex(out, r"overlap +36\.5  Plate \| Post  \[exact\]")
        rc, out = self.overlap(parts=parts, unchecked=[["Post", "Plate"]])
        self.assertEqual((rc, out.splitlines()[-1]), (1, "answers: 0 overlap, 0 touching, 0 clear, 1 OPEN"), out)
        (self.d / "proof.txt").write_text("measured elsewhere")
        (self.d / "r.csv").write_text('pair,max_mm3,reason,proof\nPlate \\| Post,,measured in another program,proof.txt\n')
        self.assertEqual(self.overlap("--reasons", self.d / "r.csv", parts=parts, unchecked=[["Post", "Plate"]])[0], 0)

    def test_cold_87_failed_batch_isolates_one_body(self):
        parts={"Good A":{"box":[[10,10,10],[0,0,0]]},"Good B":{"box":[[10,10,10],[50,0,0]]},"Broken":{"box":[[10,10,10],[90,0,0]]}}
        rc,out=self.overlap(parts=parts,fail_export=["Broken"])
        self.assertEqual(rc,1,out)
        self.assertIn("SolidCraft has 1 of it, the export 0",out)
        self.assertNotRegex(out,r"OPEN.*Good [AB]")

    def test_overlap_reasons(self):
        save(self.d / "m.glb", {"Plate": box((40, 40, 4), (0, 0, 0)), "Screw": rod(2, 10, (5, 0, 0)), "Nut": box((8, 8, 3), (5, 0, 3))})
        r = self.d / "r.csv"
        (self.d/"contact.txt").write_text("fixture contact independently measured")
        ask = lambda *rows: (r.write_text("\n".join(["pair,max_mm3,reason,proof", *(row+"contact.txt" if row.endswith(",") else row for row in rows)]) + "\n"), self.overlap("--reasons", r))[1]
        rc, out = ask(r"Plate \| Screw,51,the thread is drawn in its hole,", r"Plate \| Nut,33,the nut is pressed in here,", r"Nut \| Screw,40,thread in its nut,")
        self.assertEqual(rc, 0, out)
        rc, out = ask(r"Plate \| Screw,20,the thread is drawn in its hole,", r"Plate \| Nut,33,the nut is pressed in here,", r"Nut \| Screw,40,thread in its nut,")
        self.assertEqual(rc, 1, "a bigger overlap than the reason allows")
        self.assertIn("NO REASON", out)
        rc, out = ask(".*,999,everything is fine here,")
        self.assertEqual(rc, 1, "one line for everything")

    # ---- stl2step, maker-mesh, plain-parts
    def test_stl2step(self):
        plate = box((40, 30, 6), (0, 0, 3)).difference(rod(4, 20, (10, 0, 3)), engine="manifold").difference(box((8, 8, .2), (-10, 0, 3)), engine="manifold")
        both = trimesh.util.concatenate([plate, box((5, 5, 5), (60, 0, 2.5))])
        both.export(self.d / "y-holder.stl")
        rc, out = tool("stl2step", self.d / "y-holder.stl", self.d / "o.step", "--name", "Y holder")
        self.assertEqual(rc, 0, out)
        self.assertIn(f"Y holder 1: {len(plate.faces) - 12} triangles, 54 faces, 1 voids, {plate.volume:.3f} mm3", out)   # 6 sides and 48 of the hole; the slit is a void
        step = (self.d / "o.step").read_text()
        self.assertEqual((step.count("=BREP_WITH_VOIDS"), step.count("=MANIFOLD_SOLID_BREP"), step.count("=ADVANCED_FACE")), (1, 1, 66))
        plate.update_faces(np.arange(len(plate.faces)) > 0)
        plate.export(self.d / "torn.stl")
        rc, out = tool("stl2step", self.d / "torn.stl", self.d / "torn.step")
        self.assertEqual((rc, (self.d / "torn.step").exists()), (1, False), out)

    def test_maker_mesh(self):
        (self.d / "stl").mkdir()
        holder = box((40, 30, 6), (0, 0, 3)).difference(rod(4, 20, (10, 5, 3)), engine="manifold")
        holder.export(self.d / "stl/y-holder.stl")
        box((9, 5, 3), (0, 0, 0)).export(self.d / "stl/spare.stl")
        turned = holder.copy().apply_transform(trimesh.transformations.rotation_matrix(.7, (1, 2, 3), (4, 5, 6)))
        save(self.d / "m.glb", {"Y holder": turned, "Rail": box((9, 9, 90), (0, 90, 0))})
        ask = lambda *a: tool("maker-mesh", self.d / "m.glb", self.d / "stl", *a)
        self.assertEqual(ask()[0], 1, "a file nobody used")
        rc, out = ask("--not-fitted", "spare")
        self.assertEqual(rc, 0, out)
        self.assertEqual(ask("--not-fitted", "spare", "--grow")[0], 1)
        save(self.d / "m.glb", {"Y holder": turned.difference(box((3, 3, 99), turned.centroid), engine="manifold")})
        rc, out = ask("--not-fitted", "spare")
        self.assertRegex(out, "DIFFERS +y-holder")

    def test_plain_parts_fasteners(self):
        disc = rod(3, 1.6, (0, 0, 0))
        dent = lambda end: disc.difference(rod(1.5, 1, (0, 0, .8 * end)), engine="manifold")
        for end in (1, -1):
            save(self.d / "m.glb", {"Set screw": dent(end), "z-screw-cover": box((9, 9, 9), (20, 0, 0)).difference(box((5, 5, 9), (20, 0, 3)), engine="manifold"), "U-bolt": rod(3, 40, (40, 0, 0))})
            rc, out = tool("plain-parts", self.d / "m.glb", "--allow", "U-bolt|cover")
            self.assertEqual(rc, 0, out)
        save(self.d / "m.glb", {"Set screw": disc})
        rc, out = tool("plain-parts", self.d / "m.glb")
        self.assertEqual(rc, 1)
        self.assertIn("Set screw: screw without drive recess", out)

    # ---- guide-gallery
    def test_guide_gallery(self):
        from PIL import Image
        Image.new("RGB", (64, 48), "red").save(self.d / "a.jpg")
        here = self.d.as_uri() + "/"
        data = {"steps": [{"order": 2, "title": "Second", "media": {"gallery": [{"original": here + "gone.jpg"}]}}, {"order": 1, "title": "First", "lines": [{"title": "Turn it"}], "media": {"gallery": [{"original": here + "a.jpg"}]}}]}
        (self.d / "1.html").write_text("<script>self.__next_f.push(" + json.dumps([1, json.dumps(data)]) + ")</script>")
        (self.d / "2.html").write_text('<nav><img src="logo.png"></nav><h2>Frame</h2><p>Four screws</p><a href="a.jpg"><img src="small.jpg"></a><h2>Bed</h2><img srcset="s.jpg 100w, a.jpg 900w" src="s.jpg">')
        ask = lambda *a: tool("guide-gallery", *a, "--out", self.d / "w", "--base", here)
        rc, out = ask(self.d / "1.html", self.d / "2.html")
        self.assertEqual(rc, 0, out)
        import csv
        with open(self.d / "w/gallery.csv", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([(r["chapter"], r["step"], r["url"][len(here):]) for r in rows], [("1", "1", "a.jpg"), ("1", "2", "gone.jpg"), ("2", "1", "a.jpg"), ("2", "2", "a.jpg")])
        rc, out = ask(self.d / "1.html", self.d / "2.html", "--fetch")
        self.assertEqual(rc, 1)
        self.assertRegex(out, "FAILED .*gone.jpg")
        self.assertEqual(ask(self.d / "2.html", "--fetch")[0], 0)
        (self.d / "3.html").write_text("<div id=app></div>")
        self.assertEqual(ask(self.d / "3.html")[0], 1, "an empty page")

    # ---- sweep: a carriage on a rail between two stops, X -40 to 40
    def machine(self, extra=(), limits=(-40, 40), slides=None, cables=()):
        parts = {"Rail": box((120, 6, 4), (0, 0, 0)), "Stop left": box((5, 6, 20), (-57.5, 0, 12)), "Stop right": box((5, 6, 20), (57.5, 0, 12)),
                 "Carriage": box((30, 20, 10), (0, 0, 7)), **dict(extra)}
        node = save(self.d / "model.glb.gz", parts)
        slides = {"Carriage": ["x"], **(slides or {})}
        axes = {"x": dict(dir=[1, 0, 0], limits=list(limits), deg_per_mm=1, zero=0, sign=1)}
        if any("z" in s for s in slides.values()):
            axes["z"] = dict(dir=[0, 0, 1], limits=[0, 10], deg_per_mm=1, zero=0, sign=1)
        (self.d / "motion.json").write_text(json.dumps(dict(machine=dict(axes=axes), cables=list(cables), parts=[
            dict(n=i, name=n, m=np.eye(4).ravel().tolist(), slide=slides.get(n, [])) for n, i in node.items()])))
        return self.d

    def test_sweep_clean_and_planted(self):
        d = self.machine()
        rc, out = tool("sweep", d)
        self.assertEqual(rc, 0, out)
        self.assertIn("2 of 2 limits proven", out)
        rc, out = tool("sweep", d, "--plant")
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, r"COLLISION.*PLANTED BLOCK")

    def test_sweep_finds_thin_fin_and_far_corner(self):
        rc, out = tool("sweep", self.machine({"Fin": box((1.2, 8, 8), (30, 12, 8))}))
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, r"COLLISION.*(Fin|Carriage) \| (Fin|Carriage)")
        # only with Z up and X at its end does the mast meet the shelf
        d = self.machine({"Mast": box((4, 4, 4), (0, 8, 30)), "Shelf": box((6, 6, 2), (39, 8, 41)), "Cap": box((4, 4, 2), (0, -20, 43.1))}, slides={"Mast": ["x", "z"]})
        rc, out = tool("sweep", d)
        self.assertRegex(out, r"COLLISION.*(Mast|Shelf) \| (Mast|Shelf)  worst at x 3\d\.\d z 10\.0")

    def test_sweep_limits_reasons_and_open_mesh(self):
        rc, out = tool("sweep", self.machine(limits=(-40, 20)))
        self.assertEqual(rc, 1, out)
        self.assertIn("limit x max 20: NOT PROVEN", out)
        hook = {"Hook": box((2, 8, 8), (30, 12, 8))}
        d = self.machine(hook)
        r = d / "reasons.csv"
        (d/"contact.txt").write_text("fixture spring contact measured")
        r.write_text("pair,max_mm3,reason,proof\nCarriage \\| Hook,500,the hook is a spring and gives way,contact.txt\n")
        self.assertEqual(tool("sweep", d, "--reasons", r)[0], 0)
        r.write_text("pair,max_mm3,reason,proof\nCarriage \\| Hook,5,the hook is a spring and gives way,contact.txt\n")
        self.assertEqual(tool("sweep", d, "--reasons", r)[0], 1)         # more than was excused
        r.write_text("pair,max_mm3,reason,proof\n.*,500,everything is fine here,\n")
        self.assertEqual(tool("sweep", d, "--reasons", r)[0], 1)
        opened = box((2, 8, 8), (30, 12, 8))
        opened.update_faces(np.arange(len(opened.faces)) > 1)
        rc, out = tool("sweep", self.machine({"Hook": opened}))
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, r"OPEN.*mesh is not closed")

    def test_sweep_cable(self):
        def cable(sag):
            at = np.linspace(-40, 40, 9)
            line = lambda x: [[x * (1 - s) + 70 * s, 30, 40 + sag * 4 * s * (1 - s)] for s in np.linspace(0, 1, 25)]
            return dict(name="Loom", by="x", slide=[], radius=2, at=at.tolist(), lines=[line(x) for x in at])
        shelf = {"Shelf": box((120, 10, 4), (0, 30, 60)), "Bracket": box((4, 4, 4), (10, 30, 56))}
        self.assertEqual(tool("sweep", self.machine(shelf, cables=[cable(5)]))[0], 0)
        shelf["Bracket"] = box((4, 4, 14), (30, 30, 46))
        rc, out = tool("sweep", self.machine(shelf, cables=[cable(5)]))
        self.assertEqual(rc, 1, out)
        self.assertRegex(out, r"COLLISION.*Bracket \| Loom")

    def test_cold_70_cable_surface_and_cable_against_cable(self):
        ticks=[-40,0,40]
        def cable(name,ys):
            return dict(name=name,by="x",slide=[],radius=2,at=ticks,
                        lines=[[[0,y,40],[10,y,40],[20,y,40]] for y in ys])
        first=cable("Loom A",[30,30,30])
        second=cable("Loom B",[37.2,35.5,33.8])
        rc,out=tool("sweep",self.machine(cables=[first,second]))
        self.assertEqual(rc,1,out);self.assertRegex(out,r"COLLISION.*Loom A \| Loom B")
        second=cable("Loom B",[37.2,37.2,37.2])
        rc,out=tool("sweep",self.machine(cables=[first,second]))
        self.assertEqual(rc,0,out)

    def test_cold_77_82_joint_interior_and_stop_plane(self):
        # Old axis lines and corners never place x=3,y=4,z=2 together.
        # The second block can be reached only on the x stop plane.
        def model(block):
            bodies={"Head":box((.2,.2,.2),(0,0,0)),"Block":block}
            node=save(self.d/"model.glb.gz",bodies)
            axes={a:dict(dir=d,limits=[0,6],deg_per_mm=1) for a,d in zip("xyz",np.eye(3).tolist())}
            motion=dict(machine=dict(axes=axes),parts=[dict(n=node[n],name=n,m=np.eye(4).ravel().tolist(),slide=list("xyz") if n=="Head" else []) for n in bodies])
            (self.d/"motion.json").write_text(json.dumps(motion))
            (self.d/"limit.txt").write_text("Independent contact measurement at each limit, fixture only")
            (self.d/"reasons.csv").write_text("pair,max_mm3,reason,proof\n"+"".join(f"limit {a} {e} \\| limit,,fixture limits measured independently,limit.txt\n" for a in "xyz" for e in ("min","max")))
            return tool("sweep",self.d,"--reasons",self.d/"reasons.csv")
        rc,out=model(box((.1,.1,.1),(30,30,30)));self.assertEqual(rc,0,out)
        for centre in ((3,4,2),(6,4,2)):
            rc,out=model(box((.1,.1,.1),centre))
            self.assertEqual(rc,1,out);self.assertIn("COLLISION",out)

    def test_cold_69_inventory_kind_finds_unnamed_screw(self):
        disc=rod(3,1.6,(0,0,0));cut=disc.difference(rod(1.5,1,(0,0,.8)),engine="manifold")
        inventory=self.d/"parts.csv";inventory.write_text("name,kind\nBody84,screw\n")
        save(self.d/"m.glb",{"Body84":disc})
        # The old name-only classifier lets this fault through an allowance.
        self.assertEqual(tool("plain-parts",self.d/"m.glb","--allow","Body84")[0],0)
        rc,out=tool("plain-parts",self.d/"m.glb","--allow","Body84","--evidence",inventory)
        self.assertEqual(rc,1,out);self.assertIn("without drive recess",out)
        save(self.d/"m.glb",{"Body84":cut})
        rc,out=tool("plain-parts",self.d/"m.glb","--allow","Body84","--evidence",inventory)
        self.assertEqual(rc,0,out)

    def test_cold_71_subthreshold_limit_penetration(self):
        self.machine(limits=(-40,40.16))
        rc,out=tool("sweep",self.d)
        self.assertEqual(rc,1,out);self.assertIn("PENETRATES at the limit",out)

    def test_cold_68_contact_allowance_has_a_ceiling(self):
        import meshlib
        r=self.d/"reasons.csv"
        (self.d/"contact.txt").write_text("fixture contact measured")
        r.write_text("pair,max_mm3,reason,proof\nRibbon A \\| Ribbon B,2,folded together at the connector,contact.txt\n")
        reasons=meshlib.Reasons(r)
        self.assertTrue(reasons.find("Ribbon A","Ribbon B",1))
        self.assertIsNone(reasons.find("Ribbon A","Ribbon B",300))

    def test_cold_75_real_nut_and_solid_nut(self):
        # A screw's location may include the word nut; it is still a screw.
        nut=trimesh.creation.annulus(r_min=1,r_max=3,height=2,sections=6)
        solid=rod(3,2,(0,0,0))
        for mesh,want in ((nut,0),(solid,1)):
            save(self.d/"m.glb",{"Nut M3":mesh})
            rc,out=tool("plain-parts",self.d/"m.glb")
            self.assertEqual(rc,want,out)
        save(self.d/"m.glb",{"Screw M3x12 Z nut left 1":solid})
        rc,out=tool("plain-parts",self.d/"m.glb")
        self.assertEqual(rc,1,out);self.assertIn("screw without drive recess",out)

    # ---- publish-sc
    def test_publish_sc(self):
        import hashlib, zipfile
        sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
        def sc(path, links, **more):
            path.parent.mkdir(parents=True, exist_ok=True)
            doc = json.dumps({"links": {str(i): {"path": p, "file_sha256": h} for i, (p, h) in enumerate(links)}, **more}, separators=(",", ":"))
            with zipfile.ZipFile(path, "w") as z:
                z.writestr("document.json", doc)
                z.writestr("cache/model.json", json.dumps({"document": hashlib.sha256(doc.encode()).hexdigest()}))
            return sha(path)
        parts, work, coll = self.d / "printer-parts", self.d / "work/deep", self.d / "collection"
        foot = sc(parts / "Printer parts/Foot.sc", [])
        (parts / "parts.json").write_text("{}")
        (coll / ".git").mkdir(parents=True)
        (work / "maker").mkdir(parents=True)
        (work / "maker/plate.step").write_text("ISO-10303-21;")
        bracket = sc(work / "library/Bracket.sc", [("../../../printer-parts/Printer parts/Foot.sc", foot)])
        good = [("library/Bracket.sc", bracket), ("../../printer-parts/Printer parts/Foot.sc", foot), ("maker/plate.step", sha(work / "maker/plate.step"))]
        sc(work / "X-wired.sc", good)
        out = coll / "brands/b/m/model/x.sc"
        rc, text = tool("publish-sc", work / "X-wired.sc", out)
        self.assertEqual(rc, 0, text)
        self.assertEqual(tool("links.py", out.parent)[0], 0)
        z = zipfile.ZipFile(out)
        L = json.loads(z.read("document.json"))["links"]
        self.assertEqual([v["path"] for v in L.values()], ["library/Bracket.sc", "../../../../../printer-parts/Printer parts/Foot.sc", "maker-step/plate.step"])
        self.assertEqual(L["0"]["file_sha256"], sha(out.parent / "library/Bracket.sc"))          # the bracket's own link was rewritten too
        self.assertEqual(json.loads(z.read("cache/model.json"))["document"], hashlib.sha256(z.read("document.json")).hexdigest())
        plain = coll / "brands/b/m/model/copy.sc"
        plain.write_bytes((work / "X-wired.sc").read_bytes())                                     # what a plain copy does
        self.assertEqual(tool("links.py", plain)[0], 1)
        for name, links, more, want in (("gone", good + [("library/None.sc", "0" * 64)], {}, "None.sc is missing"), ("private", good, {"note": {"from": "/home/somebody/x"}}, "full path")):
            sc(work / f"{name}.sc", links, **more)
            rc, text = tool("publish-sc", work / f"{name}.sc", out.with_name(name + ".sc"))
            self.assertEqual((rc, out.with_name(name + ".sc").exists()), (1, False), text)
            self.assertIn(want, text)

    # ---- photo-match: a photo taken by a camera we know
    def test_photo_match(self):
        import importlib.machinery, importlib.util, os, shutil
        from PIL import Image
        L = importlib.machinery.SourceFileLoader("photo_match", str(HERE / "photo-match"))
        pm = importlib.util.module_from_spec(importlib.util.spec_from_loader("photo_match", L))
        L.exec_module(pm)
        look = np.array([-.5, .8, -.33]) / np.linalg.norm([-.5, .8, -.33])
        right = np.cross(look, [0, 0, 1.]); right /= np.linalg.norm(right)
        from scipy.spatial.transform import Rotation
        p = np.r_[Rotation.from_matrix([right, np.cross(look, right), look]).as_rotvec(), np.array([10, 5, 60]) - look * 700, np.log(1500)]
        X = np.array([[0, 0, 0], [200, 0, 0], [0, 150, 0], [200, 150, 10], [0, 0, 180], [200, 0, 170], [100, 150, 200], [-60, 40, 90], [90, -80, 30]], float) - [90, 60, 40]
        size = (1200, 900)
        uv = pm.seen(p, X, size)[0] + np.random.default_rng(2).normal(0, .8, (len(X), 2))
        Image.new("RGB", size, "white").save(self.d / "photo.jpg")
        def points(uv):
            (self.d / "p.csv").write_text("name,x,y,z,u,v\n" + "".join(f"corner {i},{x},{y},{z},{u},{v}\n" for i, ((x, y, z), (u, v)) in enumerate(zip(X, uv))))
            return tool("photo-match", "camera", self.d / "p.csv", self.d / "photo.jpg", self.d / "cam.json")
        rc, out = points(uv)
        self.assertEqual(rc, 0, out)
        c = json.loads((self.d / "cam.json").read_text())
        self.assertLess(np.linalg.norm(np.array(c["at"]) - p[3:6]), 12, out)
        if shutil.which("node") and os.getenv("CHROME") and os.getenv("PW"):
            save(self.d / "m.glb", {"Block": box((30, 30, 30), (0, 0, 0)), "Bar": box((10, 200, 10), (0, 0, 120))})
            rc, out = tool("photo-match", "view", self.d / "m.glb", self.d / "cam.json", self.d / "photo.jpg", self.d / "out.jpg", "--hide", "Bar")
            self.assertEqual(rc, 0, out)
            im = np.asarray(Image.open(self.d / "out.jpg.model.jpg").convert("L").resize(size)).astype(int)
            at = lambda q: im[tuple(pm.seen(p, np.array([q], float), size)[0][0].round().astype(int)[::-1])]
            for inside, outside in (((13, 0, 13), (0, 0, 45)), ((0, -13, 13), (0, 0, 120)), ((-13, -13, 0), (0, 0, -30))):
                self.assertLess(at(inside), 225)
                self.assertGreater(at(outside), 235)
        uv[4] = uv[5]                                                                             # the wrong corner
        rc, out = points(uv)
        self.assertEqual(rc, 1, out)
        self.assertIn('without "corner 4"', out)


if __name__ == "__main__":
    unittest.main()
