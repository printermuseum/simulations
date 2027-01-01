#!/usr/bin/env python3
"""A stand-in for solidcraft-cli in the offline tests: `run SCRIPT --in DESIGN` with joint.drive, file.export, inspect.measure and inspect.interference.
DESIGN is JSON: {"parts": {name: {"box": [size, middle], "slide": {joint: [x, y, z]}, "turn": joint, "torn": [chords at which its mesh has a hole]}},
"cables": {...}, "exact": [[a, b, mm3]], "unchecked": [[a, b]], "log": file}."""
import json
import struct
import sys

import numpy as np
import trimesh


def glb(path, bodies):
    """As SolidCraft writes it: node 0 has the name of the file, turns and scales, the bodies below it stay in millimetres, Z up."""
    B, G = bytearray(), dict(asset={"version": "2.0"}, scene=0, scenes=[{"nodes": [0]}], meshes=[], accessors=[], bufferViews=[], materials=[{}],
                             nodes=[dict(name=str(path).rsplit("/", 1)[-1].rsplit(".", 1)[0], matrix=[.001, 0, 0, 0, 0, 0, -.001, 0, 0, .001, 0, 0, 0, 0, 0, 1], children=[])])
    def put(x, kind, code):
        G["bufferViews"].append(dict(buffer=0, byteOffset=len(B), byteLength=x.nbytes)); B.extend(x.tobytes())
        G["accessors"].append(dict(bufferView=len(G["bufferViews"])-1, componentType=code, count=len(x), type=kind, **(dict(max=x.max(0).tolist(), min=x.min(0).tolist()) if kind == "VEC3" else {})))
        return len(G["accessors"]) - 1
    for name, m, M in bodies:
        V, F = m.triangles.reshape(-1, 3).astype("<f4"), np.arange(len(m.faces)*3, dtype="<u4")
        G["meshes"].append(dict(primitives=[dict(attributes=dict(POSITION=put(V, "VEC3", 5126), NORMAL=put(np.repeat(m.face_normals, 3, 0).astype("<f4"), "VEC3", 5126)), indices=put(F, "SCALAR", 5125), material=0)]))
        n = len(G["nodes"]); G["nodes"] += [dict(name=name+":1", matrix=M.T.ravel().tolist(), children=[n+1]), dict(name=name, mesh=len(G["meshes"])-1)]; G["nodes"][0]["children"].append(n)
    G["buffers"] = [dict(byteLength=len(B))]; j = json.dumps(G).encode(); j += b" " * (-len(j) % 4)
    from pathlib import Path
    Path(path).write_bytes(struct.pack("<4sII", b"glTF", 2, 28+len(j)+len(B)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(B), b"BIN\0") + bytes(B))


def main():
    a = sys.argv[1:]; script, design = json.load(open(a[1])), json.load(open(a[a.index("--in")+1])); q, answers = {}, []; studies={}
    if design.get("log"): open(design["log"], "a").write("run\n")
    for c in script["commands"]:
        p = c["params"]; answers.append({})
        if c["command"] == "motion.study": studies[p["name"]]=p["keys"]
        elif c["command"] == "motion.play":
            for key in studies[p["study"]]:
                q[str(key["joint"])]=next(value for step,value in key["points"] if step==p["step"])
        elif c["command"] == "joint.drive": q[str(p["joint"])] = p["values"][0]
        elif c["command"] == "inspect.measure": answers[-1] = {"bodies": [dict(name=n, volume_mm3=float(np.prod(d["box"][0]))) for n, d in design["parts"].items()]}
        elif c["command"] == "inspect.interference":
            left = [dict(a=x, b=y) for x, y in design.get("unchecked", [])]; answers[-1] = dict(interferences=[dict(a=x, b=y, volume_mm3=v) for x, y, v in design.get("exact", [])], unchecked=left, pairs_not_checked=len(left))
        elif c["command"] == "file.export":
            if set(p.get("bodies",design["parts"])) & set(design.get("fail_export",[])):
                sys.exit("planted unmeshable body")
            out = []
            for name, d in design["parts"].items():
                M = np.eye(4); t = np.radians(q.get(str(d.get("turn")), 0)); M[:2, :2] = [[np.cos(t), -np.sin(t)], [np.sin(t), np.cos(t)]]
                for j, v in d.get("slide", {}).items(): M[:3, 3] += np.array(v) * q.get(j, 0)
                m = trimesh.creation.box(d["box"][0]).apply_translation(d["box"][1])
                if p["chord"] in d.get("torn", []): m.update_faces(np.arange(len(m.faces)) > 0)
                out.append((name, m, M))
            for name, d in design.get("cables", {}).items():
                if name not in p.get("bodies", [name]): continue
                if p["chord"] == 2: out.append((name, trimesh.creation.box((1, 1, 1)), np.eye(4))); continue      # a pose only asks for places
                from cables import bend
                from meshlib import tube
                b = np.array(d["end"], float) + sum(np.array(v) * q.get(j, 0) for j, v in d["slide"].items())
                m = tube(bend(d["start"], d["leaves"], b, d["arrives"], d["length"]), d["radius"], 24).to_mesh64(); out.append((name, trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts), np.eye(4)))
            if p["path"].endswith(".stl"): next(m for n, m, _ in out if n in p["bodies"]).export(p["path"]); continue
            glb(p["path"], [x for x in out if x[0] in p.get("bodies", [x[0]])])
        else: sys.exit(f"fake_solidcraft: {c['command']} is not known here")
    if "--json-out" in a: json.dump(answers, open(a[a.index("--json-out")+1], "w"))


if __name__ == "__main__":
    from pathlib import Path
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[2]/"tools")]; main()
