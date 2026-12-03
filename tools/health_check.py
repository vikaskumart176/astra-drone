import time

from pymavlink import mavutil

from tools import common

SENSORS = {
    "gyro": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_3D_GYRO,
    "accel": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_3D_ACCEL,
    "mag": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_3D_MAG,
    "baro": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_ABSOLUTE_PRESSURE,
    "gps": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_GPS,
    "rc": mavutil.mavlink.MAV_SYS_STATUS_SENSOR_RC_RECEIVER,
    "ahrs": mavutil.mavlink.MAV_SYS_STATUS_AHRS,
}

common.start_log("health")
m = common.connect()

hb = m.messages["HEARTBEAT"]
print("mode:", mavutil.mode_string_v10(hb))
print("armed:", bool(hb.base_mode & mavutil.mavlink.MAV_MODE_FLAG_SAFETY_ARMED))

m.mav.command_long_send(
    m.target_system, m.target_component,
    mavutil.mavlink.MAV_CMD_REQUEST_AUTOPILOT_CAPABILITIES, 0, 1, 0, 0, 0, 0, 0, 0)
v = m.recv_match(type="AUTOPILOT_VERSION", blocking=True, timeout=3)
if v:
    sw = v.flight_sw_version
    print(f"firmware: {(sw >> 24) & 255}.{(sw >> 16) & 255}.{(sw >> 8) & 255}")
else:
    print("firmware: no reply")

m.mav.request_data_stream_send(
    m.target_system, m.target_component,
    mavutil.mavlink.MAV_DATA_STREAM_ALL, 2, 1)

last_sys, last_batt = None, 0
t0 = time.time()
while time.time() - t0 < 15:
    msg = m.recv_match(type=["STATUSTEXT", "SYS_STATUS"], blocking=True, timeout=1)
    if msg is None:
        continue
    if msg.get_type() == "STATUSTEXT":
        print("TEXT:", msg.text)
    else:
        last_sys = msg
        if time.time() - last_batt >= 3:
            print(f"BATT: {msg.voltage_battery / 1000:.2f} V  {msg.current_battery / 100:.2f} A")
            last_batt = time.time()

print("\nsensors:")
if last_sys is None:
    print("  no SYS_STATUS received")
else:
    for name, bit in SENSORS.items():
        if not last_sys.onboard_control_sensors_present & bit:
            state = "not present"
        elif last_sys.onboard_control_sensors_health & bit:
            state = "OK"
        else:
            state = "UNHEALTHY"
        print(f"  {name:6}: {state}")
