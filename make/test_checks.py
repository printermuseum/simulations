"""Small offline controls. Run with python3 make/test_checks.py."""
import contextlib
import csv
import gzip
import io
import runpy
from unittest.mock import patch
from types import SimpleNamespace
import check_made_with
from evidence import audit
import json
from pathlib import Path
from subprocess import CompletedProcess, run
import struct
import sys
import tempfile
import unittest

import numpy as np
import check

MAKE = Path(__file__).resolve().parent
sys.path.insert(0, str(MAKE/"tools"))


def fixture(path, profiles):
    """Revolve (radius, height) sections, tilt and offset to avoid world-axis assumptions."""
    data = bytearray()
    doc = dict(asset={"version": "2.0"}, nodes=[], meshes=[], accessors=[], bufferViews=[])

    def accessor(array, kind, code):
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes))
        data.extend(array.tobytes())
        i = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=i, componentType=code, type=kind,
                                     count=len(array), max=array.max(0).tolist()))
        return i

    for i, (name, sides, section) in enumerate(profiles):
        theta = np.arange(sides) * (2 * np.pi / sides)
        vertices = np.vstack([np.column_stack((r*np.cos(theta), r*np.sin(theta), np.full(sides, z)))
                              for r, z in section])
        vertices = vertices @ np.array([[.8, 0, .6], [0, 1, 0], [-.6, 0, .8]]) + [10, 20, 30]
        faces = []
        for j in range(len(vertices)):
            k = j + 1 if (j+1) % sides else j+1-sides
            a, b = (j+sides) % len(vertices), (k+sides) % len(vertices)
            faces.extend([j, k, b, j, b, a])
        v = accessor(vertices.astype("<f4"), "VEC3", 5126)
        f = accessor(np.array(faces, "<u4"), "SCALAR", 5125)
        doc["nodes"].append(dict(name=name, mesh=i))
        doc["meshes"].append(dict(primitives=[dict(attributes={"POSITION": v}, indices=f)]))
    doc["buffers"] = [dict(byteLength=len(data))]
    header = json.dumps(doc).encode()
    header += b" " * (-len(header) % 4)
    blob = struct.pack("<4sIII4s", b"glTF", 2, 28+len(header)+len(data), len(header), b"JSON")
    blob += header + struct.pack("<I4s", len(data), b"BIN\0") + data
    path.write_bytes(gzip.compress(blob) if path.suffix == ".gz" else blob)


SHAFT = [(0, 0), (1, 0), (1, 8), (2, 8), (2, 10)]
NUT = [(1, 0), (3, 0), (3, 2), (1, 2)]


class Controls(unittest.TestCase):
    def test_fasteners(self):
        profiles = [
            ("M3 screw flat", 32, SHAFT + [(0, 10)]),
            ("M3 screw domed", 32, SHAFT + [(1, 10.5), (0, 10.6)]),
            ("nut solid", 6, [(0, 0), (3, 0), (3, 2), (0, 2)]),
            ("nut round", 32, NUT),
            ("screw recessed", 6, SHAFT + [(1, 10), (1, 9), (0, 9)]),
            ("nut hex", 6, NUT),
            ("nut square", 4, NUT),
            ("lead screw", 32, SHAFT + [(0, 10)]),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, "model.glb.gz")
            fixture(path, profiles)
            with patch.object(sys, "argv", ["plain-parts", str(path), "--allow", ".*", "--min", "100"]), \
                    contextlib.redirect_stdout(io.StringIO()) as out, self.assertRaises(SystemExit) as exit:
                runpy.run_path(str(MAKE/"tools/plain-parts"), run_name="__main__")
            self.assertEqual(exit.exception.code, 1, out.getvalue())
            for name, *_ in profiles[:4]:
                self.assertIn(name, out.getvalue())
            for name, *_ in profiles[4:]:
                self.assertNotIn(name, out.getvalue())
            self.assertIn("4 faults", out.getvalue())

    def test_maker_check(self):
        "a plate that lost a pocket is found; the same plate, only turned and moved, is not"
        import hashlib, json, os, subprocess
        try: import trimesh, manifold3d
        except ImportError: self.skipTest("needs make/requirements.txt")
        from trimesh.transformations import rotation_matrix
        plate = trimesh.creation.box((60, 40, 4)).difference(trimesh.creation.cylinder(4, 20).apply_translation((20, 9, 0)))
        cut = plate.difference(trimesh.creation.box((10, 6, 4)).apply_translation((-12, 5, 3)))
        moved = plate.copy().apply_transform(rotation_matrix(1.1, (1, 2, 3))).apply_translation((50, 7, -9))
        with tempfile.TemporaryDirectory() as tmp:
            for name, mesh, want in (("moved", moved, 0), ("cut", cut, 1)):
                d = Path(tmp, name); d.mkdir()
                for f, m in (("base", plate), ("model", mesh)):
                    s = trimesh.Scene(); s.add_geometry(m, node_name="Side panel", geom_name="Side panel"); s.apply_scale(.001); (d / f"{f}.glb").write_bytes(s.export(file_type="glb"))
                (d / "ORIGIN.json").write_text(json.dumps({"kind": "recreation", "name": "X", "maker": "Y", "base": {"file": "base.glb", "sha256": hashlib.sha256((d / "base.glb").read_bytes()).hexdigest()}, "model": {"file": "model.glb"}}))
                r = subprocess.run([sys.executable, str(MAKE / "tools/maker-check"), "run", str(d)], capture_output=True, text=True, env={**os.environ, "MAKER_CHECK_APPROVALS": tmp})
                self.assertEqual(r.returncode, want, name + r.stdout + r.stderr)

    def test_overlap(self):
        def result(n, opened=0, rc=0, pair=""):
            return CompletedProcess([], rc, pair + f"answers: {n} overlap, 0 touching, 0 clear, {opened} OPEN\n", "")
        pair = "overlap        500.0  Plate | USB port  [exact] \n"
        self.assertTrue(check.overlap_ok(result(0), 0))
        self.assertTrue(check.overlap_ok(result(1, pair=pair), 1))
        for p in (result(10), result(0, 1), result(0, rc=2), result("x"), result(0, pair=pair)):
            self.assertFalse(check.overlap_ok(p, 0))
        for p in (result(11, pair=pair), result(1), result(1, 2, pair=pair),
                  result(1, rc=1, pair=pair), result(1, pair=pair.replace("Plate", "Other"))):
            self.assertFalse(check.overlap_ok(p, 1))


    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.enterContext(patch.object(check, "BAD", []))
        self.enterContext(patch.object(check, "options", SimpleNamespace(
            work_dir=self.root, only=None, timeout=600, version_timeout=60), create=True))

    def test_programs(self):
        with patch("builtins.__import__", side_effect=ImportError("missing")), \
                patch.object(check, "run", return_value=CompletedProcess([], 0, "dutchman-electronics 0.6.1", "")):
            check.programs(True)
        modules = {f"Python module {name}" for name in
                   ("numpy", "trimesh", "manifold3d", "networkx", "scipy", "rtree", "shapely", "PIL", "yaml")}
        self.assertEqual(set(check.BAD), modules)
        check.BAD.clear()
        with patch.object(check, "run", side_effect=FileNotFoundError("no such program")):
            check.programs(True)
        self.assertEqual(check.BAD, ["dutchman-electronics"])

    def test_versions_and_products(self):
        for version, rc in (("v17.9", 0), ("v18.0", 1), ("invalid", 0), ("v18.0", 0)):
            with patch.object(check, "run", return_value=CompletedProcess([], rc, version, "")):
                self.assertEqual(check.version(["node"], r"^v(\d+)\.", (18,)), version == "v18.0" and not rc)
        for output in ("good.sc", "good.glb"):
            target = self.root/output
            for rc, data in ((0, None), (1, b"partial"), (0, b"")):
                target.write_bytes(b"stale")

                def run(*args, **kwargs):
                    if data is not None:
                        target.write_bytes(data)
                    return CompletedProcess([], rc, "", "")

                with patch.object(check, "run", run), self.assertRaisesRegex(RuntimeError, "run x.json"):
                    check.produce(self.root, "x.json", [], [], output)
                self.assertFalse(target.exists())

    def test_cad_rejects_unreadable_or_wrong_results(self):
        for key, output in (("health", "1 files, 0 with faults"), ("plain", "FAULT")):
            check.options.only = key
            check.BAD.clear()
            with patch.object(check, "run", side_effect=[CompletedProcess([], rc, output, "") for rc in (0, 1)]):
                check.cad()
            self.assertEqual(len(check.BAD), 2)

    def test_evidence(self):
        path = self.root/"parts.csv"
        header = (MAKE/"template/parts.csv").read_text().strip().split(",")
        base = dict(installed=1, proof="step 2#1", source="S1", terms="T1", library="key")
        rows = [
            dict(base, kind="screw", name="foot screw", size="M3x8", head="cap", drive="hex"),
            dict(base, kind="soft", name="foot", mpn="A1", match="mark", method="datasheet", no3d="log", photo="1#3"),
            dict(base, kind="board", name="pcb", match="pads 1-2", method="dutchman", connectors="J1"),
            dict(base, kind="plug", library="connector", name="J1", mpn="B1", match="pads 1-2", method="maker3d"),
        ]
        names = [row["name"] for row in rows]

        def faults(items, meshes):
            with path.open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=header)
                writer.writeheader()
                writer.writerows(items)
            return list(audit(path, meshes and [n if isinstance(n, dict) else dict(name=n, mesh=0) for n in meshes]))

        self.assertEqual(faults(rows, names), [])
        self.assertTrue(faults(rows, names+["extra screw"]))
        self.assertTrue(faults(rows, names[:-1]))
        for i, row in enumerate(rows):
            for field in row:
                altered = rows.copy()
                altered[i] = dict(row, **{field: ""})
                self.assertTrue(faults(altered, names), (i, field))
        self.assertTrue(faults([dict(rows[0], installed=2)], None))
        self.assertTrue(faults(rows[:-1], None))
        self.assertTrue(faults(rows[:-1]+[dict(rows[-1], library="key")], None))
        # a part whose maker names no number, a rod bought by length, a board without a free layout
        plain = dict(base, searched="guide: step 3.2; photos: photo 3.2#4; files: parts list; shop: motor page", reviewed="yes", photo="photo 3.2#1", assumed="body length", match="step 3.2 and photo 3.2#4 of the label side: none printed")
        extra = [dict(plain, kind="bought", name="X motor", mpn="not published", method="photo", library="motor"),
                 dict(plain, kind="stock", name="X rod", size="8 x 370", library="rod"),
                 dict(plain, kind="board", name="main pcb", method="photo", connectors="J1", library="main", no3d="search log 4: the layout has no licence")]
        self.assertEqual(faults(rows+extra, None), [])
        for i, wrong in ((0, dict(mpn="unknown", searched="")), (0, dict(match="none found")), (0, dict(photo="")), (0, dict(assumed="")), (0, dict(mpn="A7")),
                         (1, dict(size="")), (1, dict(photo="")), (2, dict(no3d="")), (2, dict(no3d="too much work")), (2, dict(photo="")), (2, dict(assumed=""))):
            self.assertTrue(faults(rows+[dict(extra[i], **wrong)], None), wrong)
        # the screws inside a bought motor belong to the motor; a loose one beside it does not
        inside = [dict(name="X motor:1", children=[1, 2]), dict(name="Rear screw", mesh=0), dict(name="Body", mesh=0)]
        self.assertEqual(faults(extra[:1], inside), [])
        self.assertTrue(faults(extra[:1], inside+[dict(name="Rear screw", mesh=0)]))
        self.assertEqual(faults(extra[:1], ["X motor/Rear screw", "X motor/Body"]), [])
        self.assertTrue(faults(extra[:1], ["X motor/Rear screw", "X motor/Body"]*2))

    def test_model(self):
        machine = dict(axes={"x": {"limits": [0, 1]}}, switches=[dict(axis="x", lever="a", button="a")], credit="source")
        part = dict(name="a", n=0, slide=["x"])
        fixture(self.root/"model.glb.gz", [("a", 6, NUT)])

        def faults(m=machine, p=part, sample=False):
            check.BAD.clear()
            (self.root/"motion.json").write_text(json.dumps(dict(machine=m, parts=[p])))
            (self.root/"machine.json").write_text(json.dumps({"_example": True} if sample else m))
            check.model(self.root)
            return len(check.BAD)

        self.assertEqual(faults(), 0)
        for m in (dict(machine, axes={}), dict(machine, axes={"x": {}}), dict(machine, credit=""),
                  dict(machine, switches=[dict(axis="x", lever="a", button="b")])):
            self.assertTrue(faults(m))
        self.assertTrue(faults(sample=True))
        self.assertTrue(faults(p=dict(part, n=-1)))
        self.assertTrue(faults(p=dict(part, slide=[])))

    def test_draft(self):
        who = dict(model="unknown", effort="unknown")
        entry = json.dumps(dict(made_with=dict(builder=who, checker=who, rounds=1, by_hand="nothing")))
        print_dir = self.root/"prints/test"
        print_dir.mkdir(parents=True)
        with patch.object(sys, "argv", ["check_made_with.py", "--draft", str(self.root)]):
            (self.root/"machine.json").write_text(entry)
            self.assertEqual(check_made_with.main(), 1)
            (print_dir/"sim.json").write_text(entry)
            self.assertEqual(check_made_with.main(), 0)
            (self.root/"machine.json").write_text("{}")
            self.assertEqual(check_made_with.main(), 1)


    def test_look_check(self):
        with tempfile.TemporaryDirectory() as folder:
            p = run([sys.executable, str(MAKE/"tools/test_look_check.py"), folder + "/t"], cwd=folder, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout[-800:] + p.stderr[-800:])


    def test_wire_ends(self):
        from evidence import wire_faults
        wire = dict(name="X cable", kind="wire")
        parts = [wire, dict(name="J4", kind="plug"), dict(name="black housing", kind="plug"),
                 dict(name="motor", kind="bought")]
        a = dict(wire="X cable", end="A", termination="Dupont", part="black housing",
                 positions="2", colour="black", wires="red|blue", mate="J4", proof="photo 2.1#3", seen="yes", leaves="away from board")
        b = dict(a, end="B", termination="bare tinned", part="", mate="motor", proof="step 2.3")
        self.assertEqual(list(wire_faults(parts, [a, b])), [])
        self.assertEqual(list(wire_faults(parts, [a, dict(b, mate="motor/terminal 1")])), [])
        self.assertTrue(list(wire_faults(parts, [a, dict(b, mate="fan/terminal 1")])))
        for rows in ([], [a], [a, a], [a, b, b], [a, dict(b, wire="other")],
                     [dict(a, part="J4"), b], [dict(a, part=""), b], [dict(a, wires="red"), b],
                     [dict(a, proof="inferred from header"), b], [a, dict(b, mate="missing")],
                     [dict(a, termination="not known"), b]):
            self.assertTrue(list(wire_faults(parts, rows)), rows)


    def test_preflight_transcript(self):
        # Only the final detailed summary and matching pair prove an overlap.
        transcripts = {
            "health": [
                "ok    good.sc [-] failed 0, rolled back 0, routes broken 0/0, links broken 0 + out of date 0 of 0, open 0/2\n1 files, 0 with faults",
                "FAULT broken.sc [-] NOT CHECKED: not a readable .sc (12 bytes)\n1 files, 1 with faults"],
            "plain": [
                "2 bodies, 0 faults, 0 plain bodies to explain",
                "FAULT  1 x USB port: plain box, 10.0 mm\n2 bodies, 1 faults, 0 plain bodies to explain"],
            "overlap": [
                "answers: 0 overlap, 0 touching, 0 clear, 0 OPEN",
                "overlap        500.0  Plate | USB port  [exact] \nanswers: 1 overlap, 0 touching, 0 clear, 0 OPEN"],
        }
        for key, pair in transcripts.items():
            check.options.only = key
            results = [CompletedProcess([], int(i and key != "overlap"), line+"\n", "") for i, line in enumerate(pair)]
            with patch.object(check, "run", side_effect=results):
                check.cad()
            self.assertEqual(check.BAD, [])
            for result in results:
                result.returncode = 2
            with patch.object(check, "run", side_effect=results):
                check.cad()
            self.assertEqual(len(check.BAD), 2)
            check.BAD.clear()

    def test_gallery(self):
        from PIL import Image
        path = self.root/"gallery.csv"
        path.write_text("chapter,step,index,file\n1,2,3,source.png\n")
        with patch.object(sys, "argv", ["contact-sheet", str(path), str(self.root)]):
            with self.assertRaises(FileNotFoundError):
                runpy.run_path(str(MAKE/"tools/contact-sheet"))
            Image.new("RGB", (300, 220), "red").save(self.root/"source.png")
            runpy.run_path(str(MAKE/"tools/contact-sheet"))
            with Image.open(self.root/"page-001.jpg") as sheet:
                self.assertGreater(sheet.getpixel((100, 100))[0], 240)
                self.assertLess(sheet.getpixel((100, 100))[1], 10)


if __name__ == "__main__":
    unittest.main()
