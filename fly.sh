#!/bin/bash
set -eo pipefail
source "$(dirname "$0")/env.sh"
cd "$ROOT"
python3 -u mission.py 2>&1 | tee "latest/mission-$(date +%s).log"
sleep 2
python3 analyze.py | tee latest/summary.txt
python3 verify.py | tee latest/verification.txt
