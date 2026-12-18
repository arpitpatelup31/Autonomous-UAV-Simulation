"""Sample the latest MAVLink values at each GLOBAL_POSITION_INT message."""
import csv
import math
import signal
import time
from datetime import datetime, timezone
from pymavlink import mavutil

running = True


def stop(*_):
    global running
    running = False


def main():
    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    link = mavutil.mavlink_connection("udpin:127.0.0.1:14651")
    cache = {}
    with open("telemetry.csv", "x", buffering=1) as out:
        writer = csv.writer(out)
        writer.writerow("utc boot_s mode armed heartbeat_age_s fix satellites lat lon relative_m amsl_m roll_deg pitch_deg yaw_deg ground_mps climb_mps voltage_V current_A battery_pct".split())
        while running:
            m = link.recv_match(blocking=True, timeout=0.5)
            if not m or (m.get_srcSystem(), m.get_srcComponent()) != (1, 1):
                continue
            kind = m.get_type()
            now = time.monotonic()
            cache[kind] = (now, m)
            if kind != "GLOBAL_POSITION_INT":
                continue

            def value(k, key, scale=1, missing=None):
                stamp, msg = cache.get(k, (0, None))
                v = getattr(msg, key, None)
                if now - stamp <= 4 and v is not None and v != missing:
                    return round(v * scale, 6)

            stamp, hb = cache.get("HEARTBEAT", (0, None))
            fresh = hb and now - stamp <= 4
            writer.writerow([
                datetime.now(timezone.utc).isoformat(), m.time_boot_ms / 1000,
                mavutil.mode_string_v10(hb) if fresh else None,
                int(bool(hb.base_mode & 128)) if fresh else None,
                round(now - stamp, 3) if hb else None,
                value("GPS_RAW_INT", "fix_type"),
                value("GPS_RAW_INT", "satellites_visible", missing=255),
                m.lat / 1e7, m.lon / 1e7, m.relative_alt / 1000, m.alt / 1000,
                *(value("ATTITUDE", a, 180 / math.pi) for a in ("roll", "pitch", "yaw")),
                round(math.hypot(m.vx, m.vy) / 100, 3), -m.vz / 100,
                value("SYS_STATUS", "voltage_battery", .001, 65535),
                value("SYS_STATUS", "current_battery", .01, -1),
                value("SYS_STATUS", "battery_remaining", missing=-1)])
    link.close()


if __name__ == "__main__":
    main()
