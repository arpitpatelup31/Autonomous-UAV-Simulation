#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
./start-simulation.sh "${1:-iris}"
./run-mission.sh
./stop-simulation.sh
