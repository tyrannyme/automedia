#!/bin/bash
# The engine's own tests, side by side, each with a library of its own. The first render fetches the browser.
set -uo pipefail
cd "$(dirname "$0")/.."
export PYTHONUTF8=1
program=out/native/automedia; python=python3
if [[ ${OS:-} == Windows_NT ]]; then program=$program.exe; python=python; fi
mkdir -p out/tests; failed=0; runs=()
for name in author remarks projects checks; do
  "$python" "command/tests/$name.py" "$program" > "out/tests/$name.log" 2>&1 & runs+=("$!:$name")
done
for run in "${runs[@]}"; do
  if wait "${run%%:*}"; then echo "${run#*:}: passed"; else failed=1; echo "${run#*:}: FAILED"; tail -n 60 "out/tests/${run#*:}.log"; fi
done
exit $failed
