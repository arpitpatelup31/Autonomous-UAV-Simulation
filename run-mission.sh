#!/bin/bash
set -eo pipefail
source "$(dirname "$0")/simulation-env.sh"
cd "$ROOT"
python3 -u waypoint_mission.py 2>&1 | tee "latest/mission-$(date +%s).log"
sleep 2
python3 plot_flight_data.py | tee latest/summary.txt
python3 verify_flight.py | tee latest/verification.txt
