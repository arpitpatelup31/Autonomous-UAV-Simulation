#!/bin/bash
set -e
cd "$(dirname "$0")"
run=$(realpath latest)
[[ $run == "$PWD"/runs/* && -f $run/model ]] || exit 0
# Gazebo ignores the hangup from screen. Signal only launchers from this run.
for name in gz telemetry sitl; do
  [[ -f $run/$name.pid ]] || continue
  read -r pid < "$run/$name.pid"
  if [[ $pid =~ ^[0-9]+$ && $(readlink "/proc/$pid/cwd") == "$run" ]]; then
    kill -INT "$pid" 2>/dev/null || true
  fi
done
sleep 1
for session in proxy telemetry sitl gz; do
  screen -S "uav-$session" -X quit >/dev/null 2>&1 || true
done
