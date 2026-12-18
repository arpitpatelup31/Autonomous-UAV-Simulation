ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source /opt/ros/jazzy/setup.bash
source "$HOME/venv-ardupilot/bin/activate"
export GZ_VERSION=harmonic GZ_PARTITION="uav_iris_$UID" GZ_IP=127.0.0.1
export GZ_SIM_SYSTEM_PLUGIN_PATH="$ROOT/plugin-build:$GZ_SIM_SYSTEM_PLUGIN_PATH"
export GZ_SIM_RESOURCE_PATH="$ROOT/ardupilot_gazebo/models:$ROOT/ardupilot_gazebo/worlds:$GZ_SIM_RESOURCE_PATH"
export MAVLINK20=1
