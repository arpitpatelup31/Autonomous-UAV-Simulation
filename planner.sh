#!/bin/bash
set -e
cd "$(dirname "$0")/planner"
export PATH="$PWD/usr/bin:$PATH"
export MONO_GAC_PREFIX="$PWD/usr"
export MONO_CFG_DIR="$PWD/etc"
export MONO_PATH="$PWD/usr/lib/mono/4.5"
export LD_LIBRARY_PATH="$PWD/usr/lib:$LD_LIBRARY_PATH"
export HOME="$PWD/home" XDG_CONFIG_HOME="$PWD/home/.config" XDG_DATA_HOME="$PWD/home/.local/share"
mkdir -p "$HOME"
if [[ ! -d "$XDG_CONFIG_HOME/.mono/certs" ]]; then mono "$MONO_PATH/cert-sync.exe" --user /etc/ssl/certs/ca-certificates.crt >cert-sync.log; fi
if [[ $# == 0 ]]; then set -- -port UDP -baud 115200; fi
exec ./MissionPlanner-linux-x86_64/run.sh "$@"
