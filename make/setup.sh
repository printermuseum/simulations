#!/usr/bin/env bash
# One setup for every tool: a Python venv in make/.venv, playwright-core in make/node_modules, and a browser for the pictures.
# Run again at any time. It installs nothing outside make/.   Needs: python3 3.11+ with venv, node 18+ with npm.
#   make/setup.sh               then:  . make/env.sh
#   CHROME=/path/to/chrome make/setup.sh     use a browser you already have, download none
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"; M=$PWD
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "python3 3.11 or newer is needed"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
npm install --no-audit --no-fund --silent
chrome=${CHROME:-}
if [ -z "$chrome" ]; then
  PLAYWRIGHT_BROWSERS_PATH=$M/.browsers npx playwright-core install chromium-headless-shell
  chrome=$(find "$M/.browsers" -type f \( -name headless_shell -o -name chrome-headless-shell \) | head -1)
  [ -n "$chrome" ] || { echo "no browser after the download"; exit 1; }
  "$chrome" --version >/dev/null 2>&1 || echo "The browser needs system libraries. Run once:  (cd $M && sudo npx playwright-core install-deps chromium-headless-shell)"
fi
{
  echo "# written by setup.sh"
  echo "export PATH=\"$M/.venv/bin:\$PATH\""
  echo "export PW=\"$M\""
  echo "export CHROME=\"$chrome\""
  echo "export PYTHONDONTWRITEBYTECODE=1"
} > env.sh
echo "done. Now:  . $M/env.sh && python3 $M/check.py"
