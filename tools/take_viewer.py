#!/usr/bin/env python3
"""Renew kit/view and view.sha256 from a local printermuseum/viewer checkout. No network."""
import argparse
import hashlib
from pathlib import Path
import shutil

KIT=Path(__file__).resolve().parents[1]


def take(checkout, kit=KIT):
    source=Path(checkout)/'view'; destination=Path(kit)/'view'
    files=sorted(p for p in source.rglob('*') if p.is_file())
    if not files or not (source/'viewer.js').is_file(): raise ValueError('checkout has no view/viewer.js')
    # Validate everything before replacing the vendored tree.
    if any(p.is_symlink() for p in source.rglob('*')): raise ValueError('viewer must not contain symbolic links')
    if source.resolve()==destination.resolve(): raise ValueError('source is kit/view')
    if destination.exists():shutil.rmtree(destination)
    shutil.copytree(source,destination)
    (Path(kit)/'view.sha256').write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  view/'+p.relative_to(source).as_posix()+'\n' for p in files))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);a=p.parse_args();take(a.checkout)

if __name__=='__main__':main()
