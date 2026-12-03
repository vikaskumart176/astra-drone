import datetime
import glob
import os
import sys
import time

from pymavlink import mavutil

from config import settings

_log_file = None

PORT_PATTERNS = [
    "/dev/serial/by-id/*ArduPilot*",
    "/dev/serial/by-id/*PX4*",
    "/dev/serial/by-id/*3D_Robotics*",
    "/dev/serial/by-id/*Pixhawk*",
    "/dev/ttyACM*",
]


class _Tee:
    def __init__(self, screen, file):
        self.screen, self.file = screen, file

    def write(self, s):
        self.screen.write(s)
        self.file.write(s)
        return len(s)

    def flush(self):
        self.screen.flush()
        self.file.flush()


def start_log(category):
    global _log_file
    name = os.path.splitext(os.path.basename(sys.argv[0]))[0]
    folder = os.path.join(settings.LOG_DIR, datetime.date.today().isoformat(), category)
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"{datetime.datetime.now():%H%M%S}_{name}.txt")
    _log_file = open(path, "w", buffering=1)
    sys.stdout = _Tee(sys.__stdout__, _log_file)
    print(f"log: {path}")
    return path


def note(text):
    if _log_file:
        _log_file.write(text + "\n")


def find_port():
    if settings.PORT != "auto":
        return settings.PORT
    for pattern in PORT_PATTERNS:
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[0]
    sys.exit("no Pixhawk found: check the USB data cable, or set DRONE_PORT")


def connect():
    port = find_port()
    print(f"port: {port}")
    m = mavutil.mavlink_connection(port, baud=settings.BAUD)
    print("waiting for heartbeat...")
    if m.wait_heartbeat(timeout=10) is None:
        sys.exit("no heartbeat in 10 s")
    print(f"connected: sys {m.target_system} comp {m.target_component}")
    return m


def _pid(msg):
    p = msg.param_id
    if isinstance(p, bytes):
        p = p.decode("utf-8", "ignore")
    return p.strip("\x00")


def get_param(m, name, timeout=3):
    for _ in range(2):
        m.mav.param_request_read_send(m.target_system, m.target_component, name.encode(), -1)
        t0 = time.time()
        while time.time() - t0 < timeout:
            msg = m.recv_match(type="PARAM_VALUE", blocking=True, timeout=1)
            if msg and _pid(msg) == name:
                return msg.param_value
    return None


def motor_spin(m, instance, pct, secs):
    m.mav.command_long_send(
        m.target_system, m.target_component,
        mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST, 0,
        instance, mavutil.mavlink.MOTOR_TEST_THROTTLE_PERCENT, pct, secs, 0, 0, 0)
    t0 = time.time()
    while time.time() - t0 < 3:
        ack = m.recv_match(type="COMMAND_ACK", blocking=True, timeout=1)
        if ack and ack.command == mavutil.mavlink.MAV_CMD_DO_MOTOR_TEST:
            return ack.result
    return None
