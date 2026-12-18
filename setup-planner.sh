#!/bin/bash
set -eo pipefail
cd "$(dirname "$0")"
mkdir -p planner/debs
cd planner
if ! test -d MissionPlanner-linux-x86_64; then
  curl -fL -o mp.tar.gz https://github.com/ArduPilot/MissionPlanner/releases/download/linux-latest/MissionPlanner-linux-x86_64.tar.gz
  tar -xzf mp.tar.gz
fi
cd debs
apt-get -s install mono-runtime libgdiplus fonts-dejavu-core libmono-system-windows-forms4.0-cil libmono-system-web-extensions4.0-cil libmono-system-management4.0-cil libmono-system-servicemodel4.0a-cil libmono-system-data-entity4.0-cil libmono-system-net-http4.0-cil libgl1 libgl1-mesa-dri ca-certificates-mono | awk '/^Inst /{print $2}' | xargs -r apt-get download
for pkg in *.deb; do dpkg-deb -x "$pkg" ..; done
