#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
./start.sh "${1:-iris}"
./fly.sh
./stop.sh
