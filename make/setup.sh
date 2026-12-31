#!/usr/bin/env bash
# One setup for every tool: a Python venv in make/.venv, playwright-core in make/node_modules, and a browser for the pictures.
# Also dutchman-electronics (boards from their layout files), a released program for Linux and macOS, in make/.bin.
# --cad-only needs Python 3.11+ with venv. Full setup also needs Node 18+ and npm.
#   make/setup.sh               then:  . make/env.sh
#   CHROME=/path/to/chrome make/setup.sh     use a browser you already have, download none
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"; M=$PWD
case "${1:-}" in ""|--cad-only) ;; *) echo "usage: make/setup.sh [--cad-only]" >&2; exit 2 ;; esac
export HOME="$M/.work/home" TMPDIR="$M/.work/tmp" XDG_CACHE_HOME="$M/.work/cache"
export PIP_CACHE_DIR="$XDG_CACHE_HOME/pip" npm_config_cache="$XDG_CACHE_HOME/npm"
mkdir -p "$HOME" "$TMPDIR" "$XDG_CACHE_HOME"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "python3 3.11 or newer is needed"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
de=0.6.1; case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) at=x86_64-unknown-linux-gnu sum=1eaf5138e032f769073d145b5656b2460522f7d3d3511a17b7a33df435a9ded7 ;;
  Linux-aarch64) at=aarch64-unknown-linux-gnu sum=dcda508b3cd81990cdea8d5cd56fbd0c1b5f3ab617585def1ad504ec4efe1c58 ;;
  Darwin-*) at=macos-universal sum=feb7533d1e21999bb402d1ac80694bb4325e61f4e23d13215ebf369a1f5fcfdd ;;
  *) at= ;;
esac
if command -v dutchman-electronics >/dev/null; then echo "dutchman-electronics is here already"
elif [ -z "$at" ]; then echo "No released dutchman-electronics for this computer: build it from https://github.com/dutchman-cad/dutchman-electronics (needs Rust)"
elif [ ! -x .bin/dutchman-electronics ]; then
  n=dutchman-electronics-$de-$at; rm -rf "$TMPDIR/$n"*; mkdir -p .bin
  python3 -c 'import sys, urllib.request as u; open(sys.argv[2], "wb").write(u.urlopen(sys.argv[1], timeout=120).read())' "https://github.com/dutchman-cad/dutchman-electronics/releases/download/v$de/$n.tar.gz" "$TMPDIR/$n.tar.gz"
  python3 -c 'import hashlib, sys; sys.exit(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest() != sys.argv[2])' "$TMPDIR/$n.tar.gz" "$sum" || { echo "dutchman-electronics: wrong checksum"; exit 1; }
  tar xzf "$TMPDIR/$n.tar.gz" -C "$TMPDIR"; mv "$TMPDIR/$n/dutchman-electronics" .bin/
fi
chrome=${CHROME:-}
if [ "${1:-}" != --cad-only ]; then
  node -e 'process.exit(Number(process.versions.node.split(".")[0]) < 18 ? 1 : 0)' || { echo "Node 18+ required"; exit 1; }
  npm install --no-audit --no-fund --silent
  if [ -z "$chrome" ] && ! PLAYWRIGHT_BROWSERS_PATH=$M/.browsers npx playwright-core install chromium-headless-shell; then
    # no build for this system: use a browser that is already here
    for b in google-chrome google-chrome-stable chromium chromium-browser; do chrome=$(command -v "$b") && break; done || true
    [ -n "$chrome" ] || { echo "No browser could be downloaded for this system. Install Chrome or Chromium and run:  CHROME=/path/to/chrome make/setup.sh"; exit 1; }
    echo "Using $chrome"
  fi
  if [ -z "$chrome" ]; then
    chrome=$(find "$M/.browsers" -type f \( -name headless_shell -o -name chrome-headless-shell \) | head -1)
    [ -n "$chrome" ] || { echo "no browser after the download"; exit 1; }
    "$chrome" --version >/dev/null 2>&1 || echo "The browser needs system libraries. Run once:  (cd $M && sudo npx playwright-core install-deps chromium-headless-shell)"
  fi
fi
{
  echo "# written by setup.sh"
  echo "export PATH=\"$M/.venv/bin:$M/.bin:\$PATH\""
  echo "export PW=\"$M\""
  echo "export CHROME=\"$chrome\""
  echo "export PYTHONDONTWRITEBYTECODE=1"
} > env.sh
echo "done. Now:  . $M/env.sh && python3 $M/check.py ${1:-}"
