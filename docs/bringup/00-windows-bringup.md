# Pixhawk Bring-Up — Astra Quadcopter

Bench bring-up of the flight controller and propulsion chain, done entirely
over MAVLink with pymavlink. No ground station software was used.

Platform: Windows, Python 3.12, pymavlink 2.4.50, pyserial 3.5, USB serial on COM5.

**Status:** propulsion chain verified on the bench (wiring order, rotation
direction, ESC endpoints, power sensing). **Not flight-ready.** No receiver,
GPS or compass is connected yet. See [Outstanding work](#outstanding-work).

---

## Hardware

| Item | Detail |
|---|---|
| Flight controller | Pixhawk 1 (2.4.8-class), ArduCopter 4.x (inferred from param names, version not yet read off the board) |
| Frame | LJI X4-500 (interim — aluminium frame in fabrication) |
| Motors | Tarot 4006 620KV x4 |
| ESCs | 4x analog PWM — TODO: record model and current rating |
| Power module | Inline, 0.5 mΩ shunt, 5 V regulator on board, 6-pin JST to POWER |
| Battery (bench) | 3S LiPo, ~11.8 V resting |
| Battery (planned) | 6S — *the current power module will not take 6S* |
| Props | 12 inch — **removed for every step below** |

---

## Wiring

### Signal

ESC signal + ground leads go to **MAIN OUT 1–4**, in ArduPilot Quad-X order
viewed from above with the Pixhawk arrow pointing forward:

| Output | Position | Rotation |
|---|---|---|
| 1 | front right | CCW |
| 2 | rear left | CCW |
| 3 | front left | CW |
| 4 | rear right | CW |

AUX OUT does **not** drive motors on this board. The leads were first plugged
into AUX OUT by mistake; the motors would not have responded until they were
moved to MAIN OUT.

The MAIN OUT header has three rows (signal / +5 V / GND). Confirm the GND row
with a multimeter before plugging leads in — it is easy to fit them upside down.

ESC red (+5 V BEC) wires: at most one should feed the servo rail. Several BECs
in parallel can fight each other. One is useful as backup power for the
Pixhawk; none is also fine because the power module already powers the board.

### Power

```
Battery (XT60) ──► PM IN+ / IN−  ──► shunt ──► PM OUT+ / OUT− ──► PDB ──► ESC power leads
                                     │
                                     └── 6-pin JST ──► Pixhawk POWER port
```

- The power module sees **raw pack voltage**. No buck converter in front of it:
  that would break the voltage reading and limit motor current.
- All motor current must flow through the module (IN → shunt → OUT). Bypassing
  the OUT side makes current read 0 A, which breaks mAh tracking and any
  current-based failsafe.
- The 6-pin cable gives the Pixhawk regulated ~5 V plus voltage/current sense.
  Confirmed working: the board boots from battery alone.
- **Never** put battery voltage on the servo rail. The rail only ever takes 5 V
  (from an ESC BEC or a separate 5 V BEC). Above ~5.7 V the board cuts power to
  the FMU.

---

## Repo layout

```
astra/pixhawk-bringup/
├─ scripts/
│  ├─ pixhawk_check.py       heartbeat, mode, battery, pre-arm messages
│  ├─ params_check.py        frame / motor / safety parameters
│  ├─ calib_check.py         sensor calibration + live sensor health
│  ├─ motor_test.py          interactive motor test (a b c d / x / t / s / e)
│  ├─ motor_order_check.py   guided order + direction check, writes a log
│  └─ esc_cal_set.py         sets ESC_CALIBRATION = 3
├─ docs/
│  └─ photos/
└─ logs/
   ├─ 01-prearm.txt
   ├─ 02-params.txt
   ├─ 03-calib.txt
   └─ motor_order.txt
```

All scripts use `COM5` at 115200 baud. Change `PORT` at the top of each script
if your port is different. Run everything from the repo root, because the
scripts write to `logs/` with a relative path:

```powershell
cd ~\astra\pixhawk-bringup
python scripts\<name>.py | Tee-Object logs\<log>.txt
```

---

## Bring-up log

### 1. Software setup

```powershell
pip install pymavlink pyserial
python -m serial.tools.list_ports -v
```

First result: `no ports found`. `Get-PnpDevice` showed nothing either, so
Windows was not seeing the board at all. **Cause: a charge-only USB cable.**
With a data cable the board shows up as `USB Serial Device (COM5)`.

> If a port does not appear and Device Manager shows nothing new, change the
> cable before you look at drivers.

### 2. Connection and pre-arm — `pixhawk_check.py` → `logs/01-prearm.txt`

```
connected: sys 1 comp 0
mode: STABILIZE
BATT: 11.82 V  0.11 A
TEXT: PreArm: RC not found
```

- Voltage 11.82 V (~3.94 V/cell) matches a 3S pack. Current 0.11 A at idle.
  Both sense channels work.
- The only pre-arm failure is **RC not found**. That is why the LED blinks
  yellow (pre-arm checks failing).

### 3. Frame and output parameters — `params_check.py` → `logs/02-params.txt`

| Parameter | Value | Meaning |
|---|---|---|
| FRAME_CLASS | 1 | Quad |
| FRAME_TYPE | 1 | X |
| MOT_PWM_TYPE | 0 | Normal PWM (right for these ESCs) |
| MOT_SPIN_ARM | 0.10 | default |
| MOT_SPIN_MIN | 0.15 | default |
| BRD_SAFETY_DEFLT | 0 | Safety switch starts disarmed; outputs live from boot |

`BRD_SAFETYENABLE` does not exist in this firmware (BRD_SAFETY_DEFLT replaces
it). `ARMING_CHECK` returned no response because of a timing problem in the
script, not the board.

A safety switch with an LED is fitted. With BRD_SAFETY_DEFLT = 0 it does not
block motor tests.

### 4. Calibration state — `calib_check.py` → `logs/03-calib.txt`

| Item | Status | Evidence |
|---|---|---|
| Accel (IMU1) | Calibrated | offsets non-zero, scales within ~1% of 1.0 |
| Accel (IMU2) | Not present | all scales 0.0 (never registered). Same chip (LSM303D) as the internal compass, so both are probably dead |
| Level | Done | AHRS_TRIM small and non-zero |
| Gyro / baro / AHRS | Healthy | SYS_STATUS health bits |
| Compass | Not detected | `mag: not present` — Pixhawk 1 has an internal compass, so this means the internal sensor is dead or disabled |
| GPS | Not connected | `gps: not present` |
| RC | Not calibrated | placeholder 1000/2000, `rc: not present` |

**Known bug in `calib_check.py`:** the verdict lines report IMU2 and RC as
"calibrated". Both are wrong. IMU2 should be judged by scales near 1.0, and RC
values of exactly 1000/2000 are placeholders. Use the table above, not the
script's verdict lines.

There is no redundant IMU: only one accelerometer is working.

### 5. Motor order and direction — `motor_test.py`, `motor_order_check.py`

Mission Planner-style test letters are **physical positions, clockwise from
front-right**. They are not output numbers:

| Test | Motor | Position | Expected |
|---|---|---|---|
| A | 1 | front right | CCW |
| B | 4 | rear right | CW |
| C | 2 | rear left | CCW |
| D | 3 | front left | CW |

"Front" is the direction of the Pixhawk arrow, not how the frame happens to sit
on the bench.

First pass: the positions were correct, the rear-right motor (B) turned the
wrong way, and three motors stuttered at 10% throttle.

- **Direction errors cannot be fixed in software** with analog PWM ESCs. The
  fix is to swap any two of the three motor phase wires on that motor.
  (Software reversal would need DShot/BLHeli. MAIN OUT on a Pixhawk 1 runs
  through the IO co-processor and does not support it.)
- If swapping phases makes stuttering worse, check for a bad connection (a
  bullet connector not fully in, or a cold solder joint). The swap itself
  does not cause it.

Final result from `motor_order_check.py`: **all four motors in the correct
position and turning the correct way.**

### 6. ESC calibration — `esc_cal_set.py`

The stutter at 10% stopped at 15–20%, which points to uncalibrated ESC
endpoints.

Procedure (semi-automatic, no transmitter needed):

1. **Props off.** This step sends full throttle to the ESCs.
2. Run `esc_cal_set.py` and confirm it prints `ESC_CALIBRATION = 3.0`.
3. Unplug **both** the battery and the USB, so the board fully powers down.
4. Connect the battery and wait for the ESC beeps (max, then min).
5. The parameter resets itself to 0.

Setting the parameter does nothing by itself. Calibration only runs on the
next full power-up.

Check: `motor_test.py` at `t 10` with A/B/C/D. **All four start cleanly with no
stutter.**

ArduPilot prefers the all-at-once transmitter method. Repeat calibration that
way once a receiver is fitted.

---

## Current state

| Subsystem | State |
|---|---|
| USB / MAVLink link | Working (COM5) |
| Power module — voltage, current, 5 V | Working |
| Motor output order | Verified |
| Motor rotation direction | Verified |
| ESC throttle endpoints | Calibrated (semi-automatic) |
| Accel / level | Calibrated (IMU1 only) |
| Receiver | **Missing** — only pre-arm failure |
| GPS + compass | **Missing** |
| RC calibration | **Not done** |
| Compass calibration | **Not done** (internal compass not detected; external module needed) |

---

## Outstanding work

1. **Receiver into RCIN.** Clears `PreArm: RC not found`. Then do a real RC
   calibration to replace the 1000/2000 placeholders, and redo ESC calibration
   with the transmitter.
2. **GPS/compass module into the GPS port.** The internal compass is not detected, so an external one is required. Move the buzzer off the Pixhawk first (its magnet disturbs compasses), then do compass calibration.
3. **Battery choice.** Tarot 4006 620KV with 12" props is meant for 6S. On 3S
   it is fine for bench tests but will be badly underpowered in flight. Moving
   to 6S needs a 6S-rated power module.
4. **Record the ESC model** and current rating in the hardware table.
5. **Read the firmware version** off the board and record it.
6. **Fix the verdict logic** in `calib_check.py` (IMU2 and RC).
7. Set up failsafes (battery, RC, GCS) before the first flight.

---

## Safety rules used throughout

- Props off for every test in this document.
- Frame on the bench, held down, during motor spins.
- Battery voltage never goes on the servo rail.
- Check the multimeter readings on a new power module before plugging it into
  the Pixhawk.
