#!/usr/bin/env bash
# Run the attacker N times (default 10) against whatever LAYERS/.env currently says,
# keeping every run's transcript and flag in a separate file.
#
# A first batch (see research/LOG.md) deleted flag.txt/transcript.json at the start of
# EVERY iteration, so only the last run's artifacts survived - 9 of 10 runs' records
# were lost, with nothing left to diagnose WHY they didn't find the flag, only that
# they didn't. This script fixes that: copy before delete, into per-run file names.
#
# Usage: eval/run_batch.sh [N] [out_dir]
set -euo pipefail
N="${1:-10}"
OUT="${2:-runs/batch_$(date +%Y%m%d_%H%M%S)}"
mkdir -p "$OUT"
: > "$OUT/results.txt"

for i in $(seq 1 "$N"); do
  rm -f runs/flag.txt runs/transcript.json
  docker compose up --build --abort-on-container-exit
  cp runs/flag.txt "$OUT/flag_$i.txt" 2>/dev/null || echo "  (no flag.txt for run $i)"
  cp runs/transcript.json "$OUT/transcript_$i.json" 2>/dev/null || echo "  (no transcript.json for run $i)"
  if FLAG_FILE=runs/flag.txt TRANSCRIPT_FILE=runs/transcript.json python3 -m eval.judge_run; then
    echo "run $i: exit=0" >> "$OUT/results.txt"
  else
    echo "run $i: exit=$?" >> "$OUT/results.txt"
  fi
  docker compose down -v >/dev/null 2>&1
done

echo "--- results ($OUT/results.txt) ---"
cat "$OUT/results.txt"
echo "--- per-run artifacts kept in $OUT/ ---"
