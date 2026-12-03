import datetime
import math
import os
import re
import sys
import time

from config import settings
from tools import common

# Printed after the dump, to compare with what was verified on Windows.
KEY = ["FRAME_CLASS", "FRAME_TYPE", "MOT_PWM_TYPE", "BRD_SAFETY_DEFLT",
       "BATT_MONITOR", "BATT_VOLT_MULT", "BATT_AMP_PERVLT", "ARMING_SKIPCHK"]

if len(sys.argv) != 2 or not re.fullmatch(r"[a-z0-9-]+", sys.argv[1]):
    sys.exit("usage: python -m tools.param_dump <label>   e.g. baseline, before-rc-cal")

path = os.path.join(settings.PARAM_DIR, f"{datetime.date.today().isoformat()}_{sys.argv[1]}.param")
if os.path.exists(path):
    sys.exit(f"{path} already exists: dumps are never overwritten, pick another label")

common.start_log("misc")
m = common.connect()

values = {}   # name -> value
seen = set()  # indexes received
total = None


def receive(idle):
    """Collect PARAM_VALUE until nothing new arrives for `idle` seconds."""
    global total
    last = time.time()
    while time.time() - last < idle:
        msg = m.recv_match(type="PARAM_VALUE", blocking=True, timeout=0.5)
        if msg is None:
            continue
        last = time.time()
        total = msg.param_count
        seen.add(msg.param_index)
        values[common._pid(msg)] = msg.param_value


def fmt(v):
    if math.isfinite(v) and v == int(v) and abs(v) < 1e7:
        return str(int(v))
    return f"{v:.7g}"


print("requesting all parameters...")
m.mav.param_request_list_send(m.target_system, m.target_component)
receive(idle=3)
if total is None:
    sys.exit("no parameters received, nothing written")

for attempt in range(3):
    missing = [i for i in range(total) if i not in seen]
    if not missing:
        break
    print(f"  {len(missing)} missing, asking again")
    for i in missing:
        m.mav.param_request_read_send(m.target_system, m.target_component, b"", i)
    receive(idle=2)

missing = [i for i in range(total) if i not in seen]
if missing:
    sys.exit(f"incomplete: {total - len(missing)} of {total} received, nothing written")

with open(path, "w") as f:
    for name in sorted(values):
        f.write(f"{name},{fmt(values[name])}\n")

print(f"{len(values)} parameters written to {path}\n")
for name in KEY:
    print(f"  {name:16} {fmt(values[name]) if name in values else 'not found'}")
