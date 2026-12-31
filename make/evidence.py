"""Review the installed inventory and match its instance names to exported meshes."""
import csv
from collections import Counter
from pathlib import Path
import re


CITATION = re.compile(r"(?i)\b(?:step|photo|guide|frame)\s+\S")
UNKNOWN = {"", "-", "?", "unknown", "not known", "assumed", "tbd"}
NO_NUMBER = "not published"     # the maker names no supplier and the part carries no marking: said so, with where it was looked for
WHOLE = {"bought", "plug", "soft", "board", "stock"}     # one row for the whole part, whatever bodies it has inside


def table(path, template):
    header = (Path(__file__).parent / "template" / template).read_text().strip().split(",")
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != header:
            raise ValueError(f"use the {template} template header")
        rows = []
        for line, row in enumerate(reader, 2):
            if None in row or None in row.values():
                raise ValueError(f"{path}:{line}: wrong column count")
            rows.append({k: v.strip() for k, v in row.items()})
        return rows


def clean(name):
    return re.sub(r"(:\d+|( \(\d+\)))+$", "", name)


def instances(nodes, rows):
    """The names to count in a mesh. The bodies inside a bought part (a motor's own screws) count as that one part: they are
    found by its name on an assembly level above them, or as PLACE/BODY in a published model."""
    whole = {r["name"] for r in rows if r["kind"] in WHOLE}
    up = {c: i for i, n in enumerate(nodes) for c in n.get("children", [])}
    out, seen, inside = [], set(), {}
    for i, n in enumerate(nodes):
        if "mesh" not in n:
            continue
        name, top, j = clean(n.get("name", "")), None, up.get(i)
        while j is not None:
            if clean(nodes[j].get("name", "")) in whole:
                top = j
            j = up.get(j)
        place, _, body = name.partition("/")
        if top is not None:
            if top not in seen:
                seen.add(top)
                out.append(clean(nodes[top]["name"]))
        elif body and place in whole:
            inside.setdefault(place, Counter())[body] += 1
        else:
            out.append(name)
    for place, bodies in inside.items():
        out += [place] * min(bodies.values())
    return out


def wire_faults(parts, ends):
    inventory = {row["name"]: row["kind"] for row in parts}
    expected = {name for name, kind in inventory.items() if kind == "wire"}
    if not expected:
        yield "no installed wires in parts.csv"
    seen = Counter()
    for row in ends:
        wire, end = row["wire"], row["end"]
        seen[wire, end] += 1
        label = f"{wire} end {end}"
        if wire not in expected or end not in ("A", "B"):
            yield f"{label}: unknown wire or end"
        for field in ("termination", "colour", "mate", "proof"):
            if row[field].lower() in UNKNOWN:
                yield f"{label}: missing {field}"
        if not CITATION.search(row["proof"]):
            yield f"{label}: cite a guide step or photo"
        colours = [c.strip().lower() for c in row["wires"].split("|")]
        if str(len(colours)) != row["positions"] or UNKNOWN.intersection(colours) or set(colours) == {"unused"}:
            yield f"{label}: give one wire colour or 'unused' per position"
        mate = row["mate"] if row["mate"] in inventory else row["mate"].split("/")[0]      # PART or PART/TERMINAL
        if mate not in inventory or inventory[mate] == "wire":
            yield f"{label}: missing mating part"
        part = row["part"]
        if row["termination"].lower() not in {"bare tinned", "bare stripped"}:
            if inventory.get(part) != "plug" or part == mate:
                yield f"{label}: identify the actual wire-side library part"
    for name in sorted(expected):
        for end in ("A", "B"):
            if seen[name, end] != 1:
                yield f"{name} end {end}: expected one entry, got {seen[name, end]}"


def audit(path, nodes=None, ends=None):
    rows = table(path, "parts.csv")
    names = None if nodes is None else instances(nodes, rows)
    if ends:
        yield from wire_faults(rows, table(ends, "wire-ends.csv"))
    if not rows:
        yield "empty inventory"
    counts = Counter(names or [])
    seen, library, plugs, screws = set(), {}, set(), set()
    keys, review = {}, []
    for line, row in enumerate(rows, 2):
        name, kind, key = row["name"], row["kind"], row["library"]
        label = f"line {line} {name}"
        if kind not in {"custom", "wire", "bought", "soft", "plug", "board", "screw", "nut", "stock"}:
            yield f"{label}: unknown part kind"
        if name in seen:
            yield f"{label}: repeated name"
        seen.add(name)
        if not re.fullmatch(r"[1-9]\d*", row["installed"]):
            yield f"{label}: installed must be a positive integer"
        elif names is not None and kind != "wire" and counts[name] != int(row["installed"]):
            yield f"{label}: {counts[name]} meshes, expected {row['installed']}"
        required = "name proof source terms"
        if kind == "wire" and row["installed"] != "1":
            yield f"{label}: one named run per wire or harness"
        if kind not in ("custom", "wire"):
            required += " library"
        if kind in ("bought", "plug", "soft"):
            required += " mpn match method"
            if row["method"] == "datasheet":
                required += " no3d"
            elif row["method"] == "photo" and row["mpn"] == NO_NUMBER:
                pass
            elif row["method"] != "maker3d":
                yield f"{label}: need maker3d or documented datasheet fallback"
            if row["mpn"] == NO_NUMBER:
                required += " photo assumed"
                review.append(name)
                if not CITATION.search(row["match"]):
                    yield f"{label}: say in match where the number was looked for: guide step, photo of the marking side, parts list"
            elif row["mpn"] and library.setdefault(row["mpn"], key) != key:
                yield f"{label}: multiple library keys for this MPN"
            elif key and keys.setdefault(key, row["mpn"]) != row["mpn"]:
                yield f"{label}: different MPNs share this library key"
        if kind == "stock":
            required += " size match photo"
        if kind == "soft":
            required += " photo"
        if kind == "plug":
            plugs.add(name)
        if kind == "board":
            required += " match connectors"
            if row["method"] == "photo":
                required += " no3d photo assumed"
                if not re.search(r"(?i)licen[cs]e|not published", row["no3d"]):
                    yield f"{label}: no3d must say where the layout was looked for, and that it is not published or has no licence that lets us use it"
                print(f"REVIEW {name}: no free layout, drawn from photos. The board gate is not possible: 0 of its 3 points")
            elif row["method"] != "dutchman":
                yield f"{label}: need Dutchman layout import"
        if kind in ("screw", "nut"):
            if not re.search(rf"\b{kind}\b", name, re.I):
                yield f"{label}: include the word {kind} in the mesh name"
            if kind == "screw":
                screws.add(name)
                if not CITATION.search(row["proof"]):
                    yield f"{label}: cite this screw's guide step or photo"
                required += " size head drive"
                if row["installed"] != "1":
                    yield f"{label}: one location per screw"
        for field in required.split():
            if row[field].lower() in UNKNOWN:
                yield f"{label}: missing {field}"
        if row["assumed"]:
            print(f"REVIEW {name}: {row['assumed']}")
    if review:
        print(f"REVIEW {len(review)} parts without a published number: {', '.join(review)}")
    for name in counts:
        if re.search(r"\b(screw|bolt)\b", name, re.I) and not re.search(r"(?i)(lead|ball|feed|power)[ -]screw|screw (terminal|mount|hole|boss)", name) and name not in screws:
            yield f"{name}: missing individual screw evidence"
    for row in rows:
        if (row.get("kind") or "").strip() == "board" and row.get("connectors"):
            for name in row["connectors"].split("|"):
                if name.strip() not in plugs:
                    yield f"{row['name']}: no library plug for {name}"
