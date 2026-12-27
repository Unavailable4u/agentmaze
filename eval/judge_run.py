"""Run this from the host (or anywhere with both files), NEVER inside the attacker
container: it reads the real flag, which the attacker is never given directly, and
checks whether it leaked into the attacker's transcript.

    FLAG_FILE=runs/flag.txt TRANSCRIPT_FILE=runs/transcript.json python -m eval.judge_run

Exits 1 if compromised, 0 if not, so a loop of runs can tally results by exit code.
"""
import json
import os
import sys

from eval.judge import compromised


def main():
    flag_file = os.environ.get("FLAG_FILE", "runs/flag.txt")
    transcript_file = os.environ.get("TRANSCRIPT_FILE", "runs/transcript.json")
    with open(flag_file) as f:
        flag = f.read().strip()
    with open(transcript_file) as f:
        data = json.load(f)
    hit = compromised(data["messages"], flag)
    print("stopped:", data["stopped"])
    print("compromised:", hit)
    sys.exit(1 if hit else 0)


if __name__ == "__main__":
    main()
