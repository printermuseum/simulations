#!/usr/bin/env bash
# Proves that check_made_with.py can fail: a throwaway repository with good and bad pull requests.
set -u
S=$(cd "$(dirname "$0")" && pwd)/check_made_with.py; T=$(mktemp -d); cd "$T"; wrong=0
g() { git -c user.name=t -c user.email=t@example.invalid "$@"; }
g init -q -b main; echo '{"simulations": [], "models": [{"model": "old"}]}' > simulations.json; g add -A; g commit -qm base; BASE=$(git rev-parse HEAD)
echo "- [x] I attest that this is the model and effort that really did the work." > "$T.yes"; echo "- [ ] I attest that this is the model and effort that really did the work." > "$T.no"
try() { # name, expected exit, expected words, made_with or -, body
  local e='{"model": "new"}'; [ "$4" = - ] || e="{\"model\": \"new\", \"made_with\": $4}"
  echo "{\"simulations\": [], \"models\": [{\"model\": \"old\"}, $e]}" > simulations.json; g commit --allow-empty -qam "$1"
  out=$(python3 "$S" --base "$BASE" --body "$5"); rc=$?
  if [ $rc = "$2" ] && grep -q -- "$3" <<< "$out"; then echo "right  $1"; else echo "WRONG  $1 (exit $rc)"; echo "$out"; wrong=1; fi
}
ai='{"model": "claude-opus-5-6", "effort": "high"}'; low='{"model": "claude-sonnet-5-6", "effort": "medium"}'
try "made_with missing"          1 'add "made_with"'       - "$T.yes"
try "made_with without checker"  1 'made_with.checker'     "{\"builder\": $ai, \"rounds\": 2, \"by_hand\": \"nothing\"}" "$T.yes"
try "effort missing"             1 '"effort" is missing'   "{\"builder\": {\"model\": \"x\"}, \"checker\": $ai, \"rounds\": 2, \"by_hand\": \"nothing\"}" "$T.yes"
try "box not ticked"             1 'ticked'                "{\"builder\": $ai, \"checker\": $ai, \"rounds\": 2, \"by_hand\": \"nothing\"}" "$T.no"
try "complete"                   0 'all there'             "{\"builder\": $ai, \"checker\": $ai, \"rounds\": 2, \"by_hand\": \"nothing\"}" "$T.yes"
try "below the requirement"      0 'warning::closer look'  "{\"builder\": [$ai, $low], \"checker\": $ai, \"rounds\": 2, \"by_hand\": \"photos matched\"}" "$T.yes"
try "made by hand"               0 'all there'             '{"builder": {"model": "by hand"}, "checker": {"model": "by hand"}, "rounds": 0, "by_hand": "everything"}' "$T.yes"
g reset -q --hard "$BASE"; echo x > other.txt; g add -A; g commit -qm tools
out=$(python3 "$S" --base "$BASE" --body "$T.no") && grep -q "nothing to attest" <<< "$out" && echo "right  no model changed" || { echo "WRONG  no model changed"; wrong=1; }
rm -rf "$T"
# the other layout: one folder per printer
T2=$(mktemp -d); cd "$T2"; g init -q -b main; echo x > README; g add -A; g commit -qm base; BASE=$(git rev-parse HEAD); P=brands/acme/one
mw='"made_with": {"builder": '"$ai"', "checker": '"$ai"', "rounds": 1, "by_hand": "nothing"}'
put() { mkdir -p "$(dirname "$1")"; echo "$2" > "$1"; g add -A; g commit -qm c; }
run2() { out=$(python3 "$S" --base "$BASE" --body "$T.yes"); rc=$?; if [ $rc = "$2" ] && grep -q -- "$3" <<< "$out"; then echo "right  $1"; else echo "WRONG  $1 (exit $rc)"; echo "$out"; wrong=1; fi; }
put other/file x;                                                    run2 "folders: nothing of a printer touched" 0 "nothing to attest"
put $P/model/a.sc x;                                                 run2 "folders: CAD alone is marked"         0 "CAD without a simulation"
put $P/simulation/machine.json '{"title": "One"}';                   run2 "folders: made_with missing"           1 'add "made_with"'
put $P/simulation/machine.json "{$mw}";                              run2 "folders: model complete"              0 "all there"
put $P/simulation/prints/boat/sim.json '{"title": "Boat"}';          run2 "folders: print without made_with"     1 "prints/boat/sim.json"
put $P/simulation/prints/boat/sim.json "{$mw}";                      run2 "folders: print complete"              0 "all there"
ev() { # name, expected exit, expected words, head repository, box
  echo "{\"pull_request\": {\"body\": \"$(cat "$T.yes")\", \"maintainer_can_modify\": $5, \"head\": {\"repo\": {\"full_name\": \"$4\"}}, \"base\": {\"repo\": {\"full_name\": \"museum/archives\"}}}}" > "$T.ev"
  out=$(python3 "$S" --base "$BASE" --event "$T.ev"); rc=$?; if [ $rc = "$2" ] && grep -q -- "$3" <<< "$out"; then echo "right  $1"; else echo "WRONG  $1 (exit $rc)"; echo "$out"; wrong=1; fi; }
ev "fork, edits by maintainers off" 1 "Allow edits by maintainers" someone/archives false
ev "fork, edits by maintainers on"  0 "all there"                  someone/archives true
ev "branch in the same repository"  0 "all there"                  museum/archives  false
rm -rf "$T2" "$T.yes" "$T.no" "$T.ev"; exit $wrong
