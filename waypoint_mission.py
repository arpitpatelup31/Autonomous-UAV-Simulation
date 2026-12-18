"""Only connect to the dedicated second TCP port of our local SITL process."""
import csv
import math
import os
from pathlib import Path
import subprocess
import time

os.environ["MAVLINK20"] = "1"
from pymavlink import mavutil

M = mavutil.mavlink
root = Path(__file__).resolve().parent
run = (root / "latest").resolve()
binary = root / "ardupilot/build/sitl/bin/arducopter"


def connect():
    import re
    sockets = subprocess.check_output(["ss", "-ltnp", "sport = :5762"], text=True)
    pids = re.findall(r"pid=(\d+)", sockets)
    if len(pids) != 1:
        raise RuntimeError("Expected one local SITL listener on 5762")
    proc = Path("/proc") / pids[0]
    if (proc / "exe").resolve() != binary or (proc / "cwd").resolve() != run:
        raise RuntimeError("Listener does not belong to this simulation")
    return mavutil.mavlink_connection("tcp:127.0.0.1:5762", source_system=253)


def wait(types, test=lambda m: True, timeout=15):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        m = link.recv_match(blocking=True, timeout=.5)
        if not m or m.get_srcSystem() != 1 or m.get_srcComponent() != 1:
            continue
        if m.get_type() == "STATUSTEXT":
            print(m.text)
        if m.get_type() in types.split() and test(m):
            return m
    raise TimeoutError(types)


def mode(name):
    link.set_mode(link.mode_mapping()[name])
    wait("HEARTBEAT", lambda m: mavutil.mode_string_v10(m) == name)
    print("Mode", name)


def command(cmd, *args):
    link.mav.command_long_send(1, 1, cmd, 0, *args, *([0] * (7-len(args))))
    ack = wait("COMMAND_ACK", lambda m: m.command == cmd)
    if ack.result != M.MAV_RESULT_ACCEPTED:
        raise RuntimeError(str(ack))


def upload(p):
    items = []
    offsets = [(0, 0), (12, 0), (12, 12), (0, 12), (0, 0), (0, 0)]
    with (run / "plan.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["seq", "command", "lat", "lon", "alt_m"])
        for i, (north, east) in enumerate(offsets):
            lat = p.lat + round(north * 1e7 / 111320)
            lon = p.lon + round(east * 1e7 / (111320 * math.cos(math.radians(p.lat/1e7))))
            cmd = M.MAV_CMD_NAV_LAND if i == 5 else M.MAV_CMD_NAV_WAYPOINT
            z = 0 if i in (0, 5) else 5
            items.append((1, 1, i, M.MAV_FRAME_GLOBAL_RELATIVE_ALT_INT, cmd,
                          0, 1, 1 if z else 0, 0, 0, 0, lat, lon, z))
            writer.writerow([i, cmd, lat/1e7, lon/1e7, z])
    link.mav.mission_count_send(1, 1, len(items))
    for _ in range(20):
        req = wait("MISSION_REQUEST MISSION_REQUEST_INT MISSION_ACK")
        if req.get_type() == "MISSION_ACK":
            if req.type != M.MAV_MISSION_ACCEPTED:
                raise RuntimeError(str(req))
            print("Mission accepted")
            return
        link.mav.mission_item_int_send(*items[req.seq])
    raise RuntimeError("Mission upload retry limit")


def armed(h):
    return bool(h.base_mode & M.MAV_MODE_FLAG_SAFETY_ARMED)


def fly():
    if armed(wait("HEARTBEAT")):
        raise RuntimeError("Already armed")
    link.mav.request_data_stream_send(1, 1, M.MAV_DATA_STREAM_ALL, 10, 1)
    link.mav.param_request_read_send(1, 1, b"SIM_SPEEDUP", -1)
    wait("PARAM_VALUE", lambda m: m.param_id == "SIM_SPEEDUP")
    wait("GPS_RAW_INT", lambda m: m.fix_type >= 3, 60)
    wait("EKF_STATUS_REPORT", lambda m: (m.flags & M.EKF_POS_HORIZ_ABS) and not (m.flags & M.EKF_CONST_POS_MODE), 90)
    link.mav.command_long_send(1, 1, M.MAV_CMD_GET_HOME_POSITION, 0, *([0]*7))
    wait("HOME_POSITION", lambda m: m.latitude != 0)
    bit = M.MAV_SYS_STATUS_PREARM_CHECK
    wait("SYS_STATUS", lambda m: m.onboard_control_sensors_health & bit, 90)
    p = wait("GLOBAL_POSITION_INT", lambda m: abs(m.lat/1e7+35.363261)<.001 and
             abs(m.lon/1e7-149.16523)<.001)
    upload(p)
    mode("GUIDED")
    command(M.MAV_CMD_COMPONENT_ARM_DISARM, 1)
    try:
        wait("HEARTBEAT", armed)
        command(M.MAV_CMD_NAV_TAKEOFF, 0, 0, 0, 0, 0, 0, 5)
        wait("GLOBAL_POSITION_INT", lambda m: m.relative_alt >= 4750, 35)
        print("Takeoff confirmed")
        samples = []
        deadline = time.monotonic() + 45
        while not samples or samples[-1].time_boot_ms - samples[0].time_boot_ms < 5000:
            if time.monotonic() > deadline:
                raise TimeoutError("hover")
            m = wait("GLOBAL_POSITION_INT")
            if abs(m.relative_alt-5000) > 500 or math.hypot(m.vx, m.vy) > 100:
                raise RuntimeError("Hover outside tolerance")
            samples.append(m)
        print("Hover confirmed", min(m.relative_alt for m in samples),
              max(m.relative_alt for m in samples), "mm")
        mode("AUTO")
        for seq in range(1, 5):
            wait("MISSION_ITEM_REACHED", lambda m: m.seq == seq, 45)
            print("Reached", seq)
        wait("HEARTBEAT", lambda m: not armed(m), 60)
        landed = wait("GLOBAL_POSITION_INT")
        if abs(landed.relative_alt) > 500:
            raise RuntimeError("Unexpected final altitude")
        print("PASS landed and disarmed", landed.relative_alt, "mm")
    except BaseException:
        mode("LAND")
        wait("HEARTBEAT", lambda m: not armed(m), 60)
        raise


if __name__ == "__main__":
    link = connect()
    fly()
