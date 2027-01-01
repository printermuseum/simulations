"""Shared motion preflight and cable sampling. Never guess unsupported motion."""
import hashlib
from pathlib import Path


def reject_unsupported(machine, tool, motion=None):
    if machine.get('delta') or machine.get('towers'):
        raise SystemExit(f"delta: this tool can't, use the viewer for inspection; delta checking tools are pending. ({tool})")
    # These viewer effects alter geometry outside the rigid-part motion rules.
    pending = [k for k in ('panels', 'chains', 'belts', 'routedBelts', 'sleeve', 'tape', 'narrow') if machine.get(k)]
    if motion:
        pending += [f"cable {c.get('name', '?')}: {k}" for c in motion.get('cables', [])
                    for k in ('route', 'channel', 'bow', 'guide') if c.get(k) is not None]
    if pending:
        raise SystemExit(f"{tool}: NOT CHECKED: {', '.join(pending)}; use the viewer and an independent travel check before publication")


def verify_poses(folder, metadata):
    """Embedded transforms count only for the exact exported files they describe."""
    files = metadata.get('files')
    if not files or 'model.glb' not in files:
        raise SystemExit('REFUSED: poses.json has no file hashes; regenerate with tools/poses.py')
    for name, digest in files.items():
        p = Path(folder) / name
        if Path(name).name != name or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != digest:
            raise SystemExit(f'REFUSED: stale poses.json: {name} changed; regenerate with tools/poses.py')


def cable_line(c, q):
    """The viewer's legacy, grid and offset formats, with clamping at the ends."""
    import numpy as np
    def blend(ticks, value, lines):
        value = np.clip(value, ticks[0], ticks[-1])
        i = min(len(ticks)-1, max(1, int(np.searchsorted(ticks, value))))
        f = (value-ticks[i-1])/(ticks[i]-ticks[i-1])
        return lines[i-1]*(1-f)+lines[i]*f
    if 'by2' in c:
        rows = np.array([blend(c['at'], q[c['by']], np.asarray(l, float)) for l in c['lines2']])
        return blend(c['at2'], q[c['by2']], rows)
    line = np.asarray(c['lines'], float)
    for a in c.get('grid', [c]):
        line = blend(a['at'], q[a['by']], line)
    if 'offsets' in c:
        line = line + cable_line(c['offsets'], q)
    return line
