"""Plot one recorded flight without a desktop."""
import csv
import sys
from pathlib import Path
import matplotlib
# Ubuntu preloads a system mpl_toolkits namespace in this ROS virtualenv.
import mpl_toolkits
toolkits = Path(matplotlib.__file__).resolve().parent.parent / "mpl_toolkits"
if (toolkits / "mplot3d").is_dir():
    mpl_toolkits.__path__ = [str(toolkits), *mpl_toolkits.__path__]
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

run = Path(sys.argv[1] if len(sys.argv)>1 else "latest").resolve()
with (run/"telemetry.csv").open() as f:
    rows = list(csv.DictReader(f))


def col(key):
    return np.array([float(r[key] or "nan") for r in rows])


t = col("boot_s")
armed = np.flatnonzero(col("armed") == 1)
if not armed.size:
    sys.exit("No armed samples yet")
t -= t[armed[0]]
use = (t >= -2) & (t <= t[armed[-1]] + 3)
fig, axs = plt.subplots(3, 2, figsize=(13, 10), layout="constrained")
fig.suptitle(f"ArduCopter   /   {(run/'model').read_text().strip().upper()}     •     {rows[armed[0]]['utc'][:19]} UTC", fontsize=17, weight='bold')
colors = ["#006d77", "#df7026", "#4057a5"]
for ax in axs.flat:
    ax.grid(alpha=.2)
    ax.spines[['top','right']].set_visible(False)
    ax.set_axisbelow(True)
ax = axs[0,0]
lat, lon = col("lat"), col("lon")
a, b = lat[armed[0]], lon[armed[0]]
scale = 111320*np.cos(np.deg2rad(a))
if (run/"plan.csv").exists():
    plan = np.loadtxt(run/"plan.csv", delimiter=",", skiprows=1)
    ax.plot((plan[:,3]-b)*scale,(plan[:,2]-a)*111320,'o--',color=colors[1],label="Plan")
ax.plot((lon[armed]-b)*scale,(lat[armed]-a)*111320,color=colors[0],label="Estimate")
ax.set(xlabel="East (m)", ylabel="North (m)", aspect="equal")
ax.legend()
for ax, keys, unit in zip(list(axs.flat)[1:],
        ["relative_m", "ground_mps climb_mps", "roll_deg pitch_deg", "yaw_deg", "voltage_V"],
        ["Altitude (m)", "Speed (m/s)", "Attitude (°)", "Yaw (°)", "Battery (V)"]):
    for key, color in zip(keys.split(), colors):
        ax.plot(t[use], col(key)[use], color=color, label=key.split('_')[0])
    ax.set(xlabel="Seconds from arming", ylabel=unit)
    if " " in keys:
        ax.legend()
fig.savefig(run/"flight.png", dpi=150)
print(run.name, len(rows), "samples", round(t[armed[-1]],2), "s armed")
for key in ("relative_m","ground_mps","voltage_V","battery_pct","fix","heartbeat_age_s"):
    v = col(key)[armed]
    print(key, np.nanmin(v), np.nanmax(v), "missing", np.isnan(v).sum())
