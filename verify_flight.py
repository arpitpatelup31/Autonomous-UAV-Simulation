"""Independent, read-only acceptance checks on one saved simulation."""
import csv
import math
import sys
from datetime import datetime
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def verify(run):
    rows = read(run / "telemetry.csv")
    plan = read(run / "plan.csv")
    active = [r for r in rows if r["armed"] == "1"]
    require(active and rows[-1]["armed"] == "0", "Missing flight or final disarm")
    require(all(all(r.values()) for r in active), "Incomplete armed telemetry")
    require(all(datetime.fromisoformat(r["utc"]).utcoffset().total_seconds() == 0
                for r in active), "Expected UTC timestamps")
    require(all(float(a["boot_s"]) <= float(b["boot_s"])
                for a, b in zip(active, active[1:])), "Clock went backwards")
    require(min(int(r["fix"]) for r in active) >= 3, "Lost 3D fix")
    require(max(float(r["heartbeat_age_s"]) for r in active) <= 4, "Stale heartbeat")
    require(abs(float(rows[-1]["relative_m"])) <= .5, "Landing altitude")
    require(len(plan) == 6 and plan[-1]["command"] == "21", "Expected four legs and LAND")
    require(all(p["command"] == "16" for p in plan[1:5]), "Waypoint command missing")
    # Look for a continuous hover in the recorded GUIDED segment.
    start = None
    hold = 0
    for r in active:
        t = float(r["boot_s"])
        if (r["mode"] == "GUIDED" and abs(float(r["relative_m"]) - 5) <= .5
                and float(r["ground_mps"]) <= 1):
            start = t if start is None else start
            hold = max(hold, t - start)
        else:
            start = None
    require(hold >= 5, f"Only {hold:.2f}s hover")
    auto = iter(r for r in active if r["mode"] == "AUTO")
    for p in plan[1:5]:
        for r in auto:
            north = 111320 * (float(r["lat"]) - float(p["lat"]))
            east = 111320 * math.cos(math.radians(float(p["lat"]))) * (float(r["lon"]) - float(p["lon"]))
            if math.hypot(north, east) <= 1 and abs(float(r["relative_m"]) - 5) < .5:
                break
        else:
            raise ValueError(f"Missing waypoint {p['seq']}")
    params = dict(line.split()[:2] for line in (run/"mav.parm").read_text().splitlines()
                  if line.startswith("ARMING_"))
    require(float(params["ARMING_SKIPCHK"]) == 0, "Arming checks skipped")
    print(f"PASS {run.name} | {len(active)} armed samples | {hold:.2f}s in hover band | 4/4 waypoints | disarmed")


if __name__ == "__main__":
    for path in sys.argv[1:] or ["latest"]:
        verify(Path(path).resolve())
