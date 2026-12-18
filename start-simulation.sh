#!/bin/bash
set -eo pipefail
source "$(dirname "$0")/simulation-env.sh"
cd "$ROOT"
model=${1:-iris}
case "$model" in iris|quad) ;; *) echo "Use iris or quad"; exit 2;; esac
bin="$ROOT/ardupilot/build/sitl/bin/arducopter"
test -x "$bin" || { echo "Build SITL first"; exit 1; }
if screen -ls | grep -q '[.]uav-' || ss -lntu | grep -Eq ':(5760|5762|9002|14651|14550) '; then
  echo "Existing session or port in use"; exit 1
fi
mkdir -p runs
run=$(mktemp -d "$ROOT/runs/$(date -u +%Y%m%dT%H%M%SZ)-$model-XXXX")
ln -sfn "$run" latest
cd "$run"
echo "$model" > model
launch() {
  local name=$1
  shift
  screen -dmS "uav-$name" bash -c 'echo $$ >"$0.pid"; exec "$@" >"$0.log" 2>&1' "$name" "$@"
}
params="$ROOT/ardupilot/Tools/autotest/default_params"
defaults="$params/copter.parm"
if [[ $model == iris ]]; then
  test -f "$ROOT/plugin-build/libArduPilotPlugin.so"
  launch gz gz sim -s -r -v 3 iris_runway.sdf
  defaults+=",$params/gazebo-iris.parm"
  model=JSON
fi
launch telemetry python3 "$ROOT/telemetry_logger.py"
launch sitl "$bin" --model "$model" --defaults "$defaults" --home=-35.363261,149.165230,584,353
for i in {1..60}; do
  if ss -ltn | grep -q ':5760 '; then break; fi
  sleep .5
done
ss -ltn | grep -q ":5760 " || { tail sitl.log; exit 1; }
screen -L -Logfile "$run/proxy.log" -dmS uav-proxy mavproxy.py --master=tcp:127.0.0.1:5760 --out=udp:127.0.0.1:14651 --out=udp:127.0.0.1:14550 --streamrate=10
echo "$run"
for i in {1..90}; do
  if [[ -s telemetry.csv ]] && (( $(wc -l < telemetry.csv) > 3 )); then echo "Receiving telemetry"; exit 0; fi
  sleep 1
done
tail -n 8 *.log
exit 1
