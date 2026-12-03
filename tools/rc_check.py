import sys
import time

from pymavlink import mavutil

from tools import common

# Read-only: prints what ArduPilot receives from the RC receiver.
# usage: python -m tools.rc_check [seconds]   (default 10)

secs = int(sys.argv[1]) if len(sys.argv) > 1 else 10

common.start_log("misc")
m = common.connect()

m.mav.request_data_stream_send(
    m.target_system, m.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_RC_CHANNELS, 10, 1)

low = [None] * 8
high = [None] * 8
count = 0
last_print = 0
t0 = time.time()
print(f"reading RC for {secs} s (values in microseconds, 0 = no signal)\n")
print("         ch1  ch2  ch3  ch4  ch5  ch6  ch7  ch8   rssi")
while time.time() - t0 < secs:
    msg = m.recv_match(type="RC_CHANNELS", blocking=True, timeout=1)
    if msg is None:
        continue
    count += 1
    ch = [getattr(msg, f"chan{i}_raw") for i in range(1, 9)]
    for i, v in enumerate(ch):
        if v:
            low[i] = v if low[i] is None else min(low[i], v)
            high[i] = v if high[i] is None else max(high[i], v)
    if time.time() - last_print >= 0.5:
        print(f"{time.time() - t0:5.1f}s  " + " ".join(f"{v:4}" for v in ch) + f"   {msg.rssi:4}")
        last_print = time.time()

print(f"\n{count} RC_CHANNELS messages")
if count == 0:
    print("no RC_CHANNELS at all: the board is not reporting RC")
print("\nchannel  min   max   moved")
for i in range(8):
    if low[i] is None:
        print(f"  ch{i + 1}     -     -   no signal")
    else:
        span = high[i] - low[i]
        print(f"  ch{i + 1}  {low[i]:4}  {high[i]:4}   {span:4}{'  <-- moved' if span > 100 else ''}")
