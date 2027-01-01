"""Bodies of a GLB export as closed solids, in the CAD's own millimetres (Z up). For overlap-check, sweep, maker-mesh and photo-match."""
import kit_python  # noqa: F401
import gzip
import json
import struct
from pathlib import Path

import manifold3d as m3
import numpy as np

TYPES = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}
CAD = np.array([[1000., 0, 0, 0], [0, 0, -1000, 0], [0, 1000, 0, 0], [0, 0, 0, 1]])     # glTF: metres, Y up


def glb(path):
    b = Path(path).read_bytes()
    b = gzip.decompress(b) if b[:2] == b"\x1f\x8b" else b
    if b[:4] != b"glTF":
        raise ValueError(f"{path} is no GLB file")
    n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def matrix(node):
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", [0, 0, 0, 1])
    M = np.eye(4)
    M[:3, :3] = [[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]]
    M[:3, :3] *= np.array(node.get("scale", [1, 1, 1]))
    M[:3, 3] = node.get("translation", [0, 0, 0])
    return M


class Body:
    """name, path (assembly names joined by /), V and F in mm, looks [(material, first face, end)], box, solid (None: `why` says why not)."""

    def __init__(self, name, path, node, V, F, looks, solid=None, why=None):
        self.name, self.path, self.node, self.V, self.F, self.looks, self.solid, self.why = name, path, node, V, F, looks, solid, why
        self.box = np.array([V.min(0), V.max(0)])


def solid(V, F):
    """(closed solid, None) or (None, why). Doubled corners of a rendering mesh are joined; loose closed pieces are added up."""
    for eps in (1e-4, 1e-3, 5e-3):
        k, inv = np.unique(np.round(V / eps).astype(np.int64), axis=0, return_inverse=True)
        inv = inv.ravel()
        P = np.zeros((len(k), 3))
        np.add.at(P, inv, V)
        P /= np.bincount(inv)[:, None]
        f = inv[F]
        f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
        s = closed(P, f)
        if s is not None:
            return s, None
    import trimesh
    parts = [closed(p.vertices, p.faces) for p in trimesh.Trimesh(P, f, process=False).split(only_watertight=False, repair=False)]       # repair would close a hole and hide it
    if parts and all(p is not None for p in parts):
        return m3.Manifold.batch_boolean(parts, m3.OpType.Add), None
    return None, "its mesh is not closed"


def closed(V, F):
    if len(F) < 4:
        return None
    try:
        s = m3.Manifold(m3.Mesh64(vert_properties=np.asarray(V, float), tri_verts=np.asarray(F, np.uint64)))
        if s.status() == m3.Error.NoError and s.volume() < 0:
            s = m3.Manifold(m3.Mesh64(vert_properties=np.asarray(V, float), tri_verts=np.asarray(F, np.uint64)[:, ::-1]))
    except m3.ManifoldError:
        return None
    return s if s.status() == m3.Error.NoError and not s.is_empty() and s.volume() > 0 else None


def read(path, solids=True):
    G, B = glb(path)

    def acc(i):
        a = G["accessors"][i]
        v = G["bufferViews"][a["bufferView"]]
        d, c = np.dtype(TYPES[a["componentType"]]), WIDTH[a["type"]]
        return np.ndarray((a["count"], c), d, B, v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride", d.itemsize * c), d.itemsize))

    meshes, out = {}, []

    def mesh(i):
        if i not in meshes:
            V, F, L, n, k = [], [], [], 0, 0
            for q in G["meshes"][i]["primitives"]:
                if q.get("mode", 4) != 4:
                    continue
                v = acc(q["attributes"]["POSITION"]).astype(float)
                F.append((acc(q["indices"]).astype(int) if "indices" in q else np.arange(len(v))).reshape(-1, 3) + n)
                V.append(v)
                n += len(v)
                L.append((q.get("material"), k, k + len(F[-1])))
                k += len(F[-1])
            meshes[i] = (np.vstack(V), np.vstack(F), L) if V else None
        return meshes[i]

    done = {}

    def go(i, M, names):
        N = G["nodes"][i]
        M = M @ matrix(N)
        name = N.get("name") or ""
        names = names + [name] if name else names
        if "mesh" in N and mesh(N["mesh"]):
            v, F, L = mesh(N["mesh"])
            V = v @ M[:3, :3].T + M[:3, 3]
            if solids:       # one solid per mesh and size, then only moved: a machine has the same screw a hundred times
                R = M[:3, :3] / abs(np.linalg.det(M[:3, :3])) ** (1/3)
                S = np.linalg.solve(R, M[:3, :3])
                key = (N["mesh"], *S.round(6).ravel())
                if key not in done:
                    done[key] = solid(v @ S.T, F)
                s, why = done[key]
                s = s and s.transform(np.c_[R, M[:3, 3]])
                out.append(Body(name, "/".join(names), i, V, F, L, s, why))
            else:
                out.append(Body(name, "/".join(names), i, V, F, L))
        for c in N.get("children", []):
            go(c, M, names)

    for r in G["scenes"][G.get("scene", 0)]["nodes"] if G.get("scenes") else [i for i in range(len(G["nodes"])) if not any(i in n.get("children", []) for n in G["nodes"])]:
        go(r, CAD, [])
    if not out:
        raise ValueError(f"{path} holds no bodies")
    return out


def close_pairs(boxes, gap=0.):
    """Index pairs whose boxes come nearer than `gap` mm."""
    lo, hi = boxes[:, 0] - gap, boxes[:, 1]
    for i in range(len(boxes) - 1):
        for j in np.nonzero((lo[i] < hi[i+1:]).all(1) & (hi[i] > lo[i+1:]).all(1))[0] + i + 1:
            yield i, int(j)


def film(m, t):
    """What is left of a solid after shaving `t` off it along every axis: a film of contact vanishes, a real collision keeps its middle."""
    for v in ([t, 0, 0], [0, t, 0], [0, 0, t]):
        m = m ^ m.translate(v) ^ m.translate([-x for x in v])
    return m.volume()


def cable_line(c, q):
    """The middle line of a cable of cables.json for the joints q, as the viewer blends it (view/cable.js)."""
    def between(L, at, v):
        v = np.clip(v, at[0], at[-1])
        i = min(max(1, int(np.searchsorted(at, v))), len(at) - 1)
        s = (v - at[i-1]) / (at[i] - at[i-1])
        return np.asarray(L[i-1], float) * (1 - s) + np.asarray(L[i], float) * s
    return between(between(c["lines2"], c["at2"], q[c["by2"]]) if "by2" in c else c["lines"], c["at"], q[c["by"]])


def tube(line, radius, sides=8):
    """A closed tube round a line of points."""
    P = np.asarray(line, float)
    P = P[np.r_[True, np.linalg.norm(np.diff(P, axis=0), axis=1) > 1e-6]]
    T = np.gradient(P, axis=0)
    T /= np.maximum(np.linalg.norm(T, axis=1), 1e-12)[:, None]
    u = np.cross(T[0], np.eye(3)[np.argmin(abs(T[0]))])
    a = np.arange(sides) * 2 * np.pi / sides
    V = []
    for p, t in zip(P, T):
        u = u - (u @ t) * t
        u /= np.linalg.norm(u)
        V.append(p + radius * (np.cos(a)[:, None] * u + np.sin(a)[:, None] * np.cross(t, u)))
    n, k = len(P), sides
    F = [[i*k+q, i*k+(q+1) % k, (i+1)*k+(q+1) % k] for i in range(n-1) for q in range(k)] + [[i*k+q, (i+1)*k+(q+1) % k, (i+1)*k+q] for i in range(n-1) for q in range(k)]
    F += [[0, q+1, q] for q in range(1, k-1)] + [[(n-1)*k, (n-1)*k+q, (n-1)*k+q+1] for q in range(1, k-1)]
    return closed(np.vstack(V), np.array(F))


class Reasons:
    """reasons.csv: pair,max_mm3,reason,proof. `pair` is a regular expression on "A | B" (either order), `max_mm3` the most this contact may
    hold, `proof` a file (needed for a pair no mesh could answer, and for a limit). A row without a size or a reason, and a row that fits
    nothing, is a fault: an old excuse must not hide a new collision."""

    def __init__(self, path=None):
        import csv
        import re
        import math
        self.rows, self.faults = [], []
        if not path:
            return
        self.root = Path(path).resolve().parent
        with open(path, newline="") as f:
            for line, r in enumerate(csv.DictReader(f), 2):
                r = {k: (v or "").strip() for k, v in r.items() if k}
                try:
                    row = dict(re=re.compile(r["pair"]), most=float(r["max_mm3"] or 0), why=r["reason"], proof=r.get("proof", ""), kind=r.get("kind", "allowed") or "allowed", hits=0, line=line)
                except (KeyError, ValueError, re.error) as e:
                    self.faults.append(f"{path}:{line}: {e}")
                    continue
                if not math.isfinite(row["most"]) or row["most"]<0 or len(row["why"]) < 8 or row["re"].search("") or not (row["most"] > 0 or row["proof"]):
                    self.faults.append(f"{path}:{line}: needs a pair that is not everything, a reason, and max_mm3 or proof")
                elif not row["proof"] or not (self.root / row["proof"]).is_file() or not (self.root / row["proof"]).stat().st_size:
                    self.faults.append(f"{path}:{line}: proof {row['proof']} is not there")
                elif row["kind"] not in {"allowed", "as-drawn"}:
                    self.faults.append(f"{path}:{line}: kind must be allowed or as-drawn")
                elif row["kind"] == "as-drawn" and not self.maker_proof(row):
                    self.faults.append(f"{path}:{line}: as-drawn needs a hashed maker file and two named shapes")
                else:
                    self.rows.append(row)

    def maker_proof(self, row):
        import hashlib, json
        try:
            proof = json.loads((self.root / row["proof"]).read_text())
            source = self.root / proof["file"]
            if source.name.endswith((".glb", ".glb.gz")):
                names={b.name for b in read(source)}
            else:
                import re
                names=set(re.findall(r"'((?:[^']|'')*)'",source.read_text()))
            return (set(proof["shapes"]) <= names and hashlib.sha256(source.read_bytes()).hexdigest() == proof["sha256"]
                    and len(set(proof["shapes"])) == 2
                    and all(isinstance(n, str) and n.strip() for n in proof["shapes"]))
        except (OSError, ValueError, KeyError, TypeError):
            return False

    def find(self, a, b, mm3=None):
        """The reason for this overlap; mm3 None: a pair or limit that only a proof can answer."""
        for r in self.rows:
            if (r["re"].search(f"{a} | {b}") or r["re"].search(f"{b} | {a}")) and (mm3 <= r["most"] if mm3 is not None else r["proof"]):
                r["hits"] += 1
                return ("AS DRAWN: " if r["kind"] == "as-drawn" else "") + r["why"]

    def unused(self):
        return [f"reasons line {r['line']}: {r['re'].pattern} fits nothing (any more), or the overlap is bigger than it allows" for r in self.rows if not r["hits"]]
