# Autonomous quadcopter simulation with ArduCopter and Gazebo

A reproducible software-in-the-loop flight test on Ubuntu 24.04.5 x86-64. An Iris quadcopter climbs to 5 m, holds position, flies a 12 m square and lands at its starting point. ArduCopter runs the control loops and navigation. Python uploads a mission, checks acknowledgements and monitors completion.

![Iris flight analysis](examples/iris-mission-planner/flight.png)

## Review the recorded flights

From a fresh clone, run `python3 verify_flight.py examples/*` to check the four included simulations with the Python standard library. The simulator and GUI dependencies are only needed for live flights. See [environment and reproducibility](#environment-and-reproducibility) for the laptop setup.

The `examples/` folders contain the published flights. New flights stay in the local `runs/` directory. Run `python3 package_project.py` to create an interview ZIP from the source and published examples.

## Run the demonstration

Use this laptop's existing checkout. Close any previous simulation and Mission Planner first. Use a trusted network because SITL opens TCP listeners on all interfaces. Keep physical vehicles disconnected.

```bash
cd ~/UAV_Project
./run-demo.sh iris
```

The unattended demo starts the Gazebo server, runs one flight, generates a report, checks the recorded data and shuts down after success. Use `./run-demo.sh quad` for ArduPilot's internal physics model. Allow a few minutes for startup, GPS, estimator alignment and flight. Elapsed simulation time varies with rendering and CPU load.

For an interactive interview demonstration, start each line separately. Run the optional GUI commands in separate terminals.

```bash
cd ~/UAV_Project
./start-simulation.sh iris
# Optional Gazebo viewer, in another terminal in this directory
source ./simulation-env.sh && gz sim -g
# Optional Mission Planner, in another terminal
./launch-mission-planner.sh
# In the first terminal
./run-mission.sh
./stop-simulation.sh
```

Accept **14550** at Mission Planner's UDP listening-port prompt. The main window should identify ArduCopter. The tested flight uses the Gazebo server. The Gazebo viewer is optional. Close the GUI clients separately. Attach to the MAVProxy ground station with `screen -r uav-proxy` and detach with Ctrl+A followed by D. The flight script expects a fresh run. If a test fails, inspect the logs before stopping the simulation. Use `./stop-simulation.sh` after disarm. It ends the simulation processes and does not command a landing.

## Architecture

```text
Gazebo Harmonic / iris_runway
    ↕ ArduPilotPlugin, UDP 9002, servo outputs and JSON sensor state
ArduCopter SITL
    ├── TCP 5762 ↔ waypoint_mission.py (local process and run identity checked)
    └── TCP 5760 ↔ MAVProxy
                     ├── UDP 14651 → telemetry_logger.py → telemetry.csv
                     │                                 ├── plot_flight_data.py → flight.png
                     │                                 └── verify_flight.py + plan.csv + mav.parm
                     └── UDP 14550 ↔ Mission Planner
```

- Each launch creates a separate directory under `runs/` with its own simulated EEPROM, DataFlash logs, MAVProxy tlog, parameters and CSV. The `latest` symlink points to the newest run. The first recorded runs used UDP 14551 for telemetry. The dedicated 14651 port avoids a Mission Planner listener.
- The mission client verifies the simulator binary, working directory, SIM_SPEEDUP parameter, GPS fix, EKF position, home and pre-arm status. Arming uses the normal MAVLink command. No checks are skipped. A rejected command stops progression. After arming, a flight exception triggers a LAND request if the connection is available.
- Sequence 0 is the home placeholder. GUIDED handles takeoff and a five-second hover. AUTO executes four NAV_WAYPOINT items with one-second holds and NAV_LAND. The square uses a local tangent-plane approximation around the simulated Canberra location. Latitude and longitude in MISSION_ITEM_INT use degrees multiplied by ten million.
- The CSV uses UTC reception time and vehicle boot seconds. Each GLOBAL_POSITION_INT row joins the latest GPS_RAW_INT, ATTITUDE, SYS_STATUS and HEARTBEAT from system 1, component 1. Values older than four wall-clock seconds and unavailable readings are blank. Relative altitude uses home as the reference. Horizontal speed is the magnitude of north and east velocity. Climb reverses the sign of downward velocity. Yaw wraps at ±180°.
- The trajectory is the autopilot estimate. Gazebo model pose is a separate check. The model origin sits about 0.195 m above the runway at rest. Iris battery readings stayed at 12.6 V and 100%. Use the internal quad run to discuss discharge. Neither run establishes physical endurance.

## Environment and reproducibility

| Component | Verified version or revision |
|---|---|
| ArduCopter SITL | 4.8.0-dev, 85c7498257 |
| Gazebo Harmonic | Sim 8.15.0 from ROS 2 Jazzy |
| Official ardupilot_gazebo | 08b6199 |
| Pymavlink / MAVProxy | 2.4.50 / 1.8.75 |
| Matplotlib | 3.11.2 |
| Mission Planner Linux x86-64 | 1.3.83, build 1.3.9847.21122 |

The setup reuses the installed ArduPilot prerequisites, Python virtual environment, ROS Jazzy Gazebo vendor packages, OpenCV 4.6, RapidJSON, CMake, GNU Screen and GStreamer runtime. It needs Bash, iproute2, git, pkg-config, Python 3, NumPy and the packages above. No system package replacement or shell profile edits are required on this laptop.

Rebuild only when needed. The following assumes the existing ArduPilot checkout and submodules.

```bash
cd ~/UAV_Project
source ./simulation-env.sh
gz sim --versions
(cd ardupilot && ./waf configure --board sitl && ./waf copter -j8)
test -d ardupilot_gazebo || git clone https://github.com/ArduPilot/ardupilot_gazebo.git
./build-gazebo-plugin.sh
./setup-mission-planner.sh
./launch-mission-planner.sh --self-test
./launch-mission-planner.sh --gl-test
```

The plugin build uses local Ubuntu development headers in `deps/` if GStreamer pkg-config metadata is missing. Mission Planner uses a project-local Mono runtime and a copy of the system CA trust roots under `planner/home/`. The setup script downloads the Linux development release when absent. Its upstream version can change. Keep the existing archive to reproduce this build. GUI tests need an X11 display. The smoke test passed under Xvfb.

References include the [ArduPilot integration guide](https://ardupilot.org/dev/docs/sitl-with-gazebo.html), [plugin repository](https://github.com/ArduPilot/ardupilot_gazebo), [Gazebo packages](https://gazebosim.org/docs/harmonic/install_ubuntu/) and [Mission Planner Linux instructions](https://ardupilot.org/planner/docs/mission-planner-installation.html).

## Results from 18 December 2026

ArduCopter compiled successfully in 3 min 58 s. All four Gazebo shared-library targets built. The Iris world loaded ArduPilotPlugin, CameraZoomPlugin and GstCameraPlugin. Mission Planner passed its Linux and OpenGL self-tests and identified the firmware through MAVProxy on UDP 14550. The [connected HUD](examples/iris-mission-planner/mission-planner.png) shows AUTO at 5 m. Map tiles were blank in this capture.

| Run | CSV rows | Armed samples | Armed span | Hover range | Waypoints | Final relative altitude |
|---|---:|---:|---:|---:|---:|---:|
| [Internal quad](examples/sitl-baseline/flight.png) | 915 | 630 | 62.9 s | 4.877–5.068 m | 4/4 | −0.004 m |
| [Iris with Mission Planner connected during flight](examples/iris-mission-planner/flight.png) | 757 | 651 | 68.9 s | 4.870–5.060 m | 4/4 | 0.000 m |
| [Iris repeat](examples/iris-repeat/flight.png) | 807 | 690 | 68.9 s | 4.870–5.060 m | 4/4 | 0.000 m |

The [fourth flight with the Gazebo viewer](examples/iris-gazebo-viewer/flight.png) also passed, with 690 armed samples and all four waypoints reached. The CSV can contain additional rows recorded between report generation and shutdown.

Each flight reached 2.94 m/s peak horizontal speed. All disarmed automatically. In the repeat, Gazebo reported a model height of 5.189 m during flight and 0.195 m after landing. The shutdown check found no project Screen sessions or listening ports remaining. Both upstream Git working trees stayed clean.

### Recheck the evidence

```bash
source ./simulation-env.sh
python3 plot_flight_data.py examples/iris-repeat
python3 verify_flight.py examples/*
```

The independent check requires populated armed rows, UTC timestamps, monotonic boot time, 3D fix, heartbeat age at most 4 seconds, at least 5 seconds in the hover band, sequential passes within 1 m of each waypoint at 5 ± 0.5 m, final disarm within 0.5 m of home altitude, and ARMING_SKIPCHK equal to zero. Its hover test allows horizontal speed up to 1 m/s. CSV rows before GPS lock may be incomplete. The flight controller's waypoint acknowledgements are also captured in the mission logs.

## Troubleshooting and limits

| Symptom | Action or interpretation |
|---|---|
| Waiting for home or missing GPS | The first baseline attempt correctly rejected arming. The client now waits for EKF and home confirmation. Check proxy.log and let the estimator converge. Never force arm. |
| PrecLand: Failsafe Measures | The upstream Iris defaults enable precision landing. No target was provided in the runway test. The autopilot completed its fallback descent on both runs. Precision landing accuracy is untested. |
| Gazebo has no motion | Confirm the server is running with the JSON model, inspect gz.log and sitl.log, then source simulation-env.sh before attaching a viewer. Camera streaming is untested. |
| Port already used | Close Mission Planner before launch. Inspect screen -ls and ss -ltunp. Stop only your own previous simulation. |
| Mission Planner cannot connect | Start the simulator first. Use the explicit UDP prompt on 14550. AutoConnect alone produced a socket error on Mono. Camera discovery also timed out. The telemetry connection worked. |
| GUI messages about BadWindow | The first desktop smoke test encountered X11 errors. The isolated Xvfb test passed. MAVProxy is available without the GUI. |
| Blank map or terrain fetch warning | Online imagery and elevation downloads are separate from the simulated relative-altitude mission. MAVProxy reported an SRTM index decode warning on the baseline run. |
| Battery stays full | The external JSON model supplied no changing battery load. The baseline recorded a drop from 100% to 86%. |
| Report missing | Inspect the run's mission log. After disarm, rerun plot_flight_data.py and verify_flight.py against the saved directory. A failed demo leaves the processes available for diagnosis. |

## Interview walkthrough

1. Explain why the baseline isolates mission and MAVLink faults before Gazebo adds an external physics engine.
2. Show the square and altitude plot. Compare mission acknowledgements against the recorded track. Explain why comparing two autopilot outputs alone cannot establish absolute position accuracy.
3. Describe the rejected early arm and explain the readiness checks. Discuss why each run has separate state and why only SITL can be selected.
4. Compare the battery curves and the precision-landing fallback. State the scope clearly. These are simulated navigation tests without obstacle avoidance, validated energy dynamics, physical hardware or a precision-landing beacon.

The portable interview ZIP contains application code, documentation and selected evidence. External repositories, build outputs, GUI binaries and full raw logs remain on the laptop. To reconstruct a separate checkout, obtain [ArduPilot](https://github.com/ArduPilot/ardupilot) and [ardupilot_gazebo](https://github.com/ArduPilot/ardupilot_gazebo) at the revisions above, initialize ArduPilot submodules and supply the same dependencies before rebuilding.
