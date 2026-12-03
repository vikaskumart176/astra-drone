# Astra drone — project context

Quadcopter bring-up project. Read this fully before doing anything.

## Who I am / how to work with me
- ECE student (RVCE). Be blunt and honest, no sugar-coating. If something I ask is unsafe or wrong, say so.
- Go ONE step at a time. After each step, tell me what to check and wait for me to confirm before moving on.
- Explain briefly why each step matters.

## Project
- Repo: ~/astra/astra-drone (public, github.com/vikaskumart176/astra-drone), Fedora 44, Python 3.14.3
- venv at .venv (shell alias `drone` = cd + activate). pymavlink 2.4.50, pyserial 3.5 pinned in requirements.txt
- User is in the dialout group; ModemManager is disabled (it grabs ttyACM devices)
- Run all scripts from the repo root as modules: `python -m tools.<name>`

## Repo structure and rules
- config/settings.py — PORT ("auto" searches /dev/serial/by-id, override with DRONE_PORT), BAUD 115200
- tools/common.py — start_log(category), note(), find_port(), connect(), get_param(), motor_spin()
- tools/health_check.py — heartbeat, mode, firmware version, battery, STATUSTEXT, sensor health
- tools/motor_test.py — interactive single-motor test (a/b/c/d, x stop, t pct max 30, s sec, e exit)
- logs/<YYYY-MM-DD>/<category>/<HHMMSS>_<script>.txt — written automatically, raw, NEVER edited
  categories: health, calibration, motors, esc, power, misc
- params/ — full parameter dumps, dated (e.g. 2026-12-03_baseline.param). Dump BEFORE and AFTER every param change.
- docs/bringup/ (one file per milestone), docs/procedures/ (repeatable checklists), hardware/ (wiring.md, bom.md, photos/)
- CHANGELOG.md — one entry per work session: date, who, what changed, result
- Commit format: `area: what changed` (e.g. `esc: semi-auto calibration`). One logical change per commit.
- Branch per task, merge to main only after bench verification. Tag milestones (next: v0.1-bench-propulsion).
- Never force-push main. Never commit secrets.

## Hardware
- Pixhawk 1 (2.4.8 clone), ArduCopter (exact version unknown — health_check prints it)
- Frame LJI X4-500 (interim; aluminium frame being made), Tarot 4006 620KV motors, 12" props
- 4x analog PWM ESCs (model unknown), MOT_PWM_TYPE=0
- Power module with 5V regulator + 0.5 mOhm shunt -> POWER port. Battery -> PM IN, PM OUT -> PDB -> ESCs
- Bench battery 3S (~11.8 V). Planned 6S, but the current PM won't take 6S, and 620KV on 3S is underpowered for flight.
- Receiver: FlySky FS-iA10B (on frame, not yet configured). Plan: PPM/CH1 -> Pixhawk RCIN, transmitter output mode set to PPM.
- Buzzer is mounted on top of the Pixhawk — must move it away before any compass work.

## Already verified (on Windows, Nov 2026)
Full notes: docs/bringup/00-windows-bringup.md — read them.
- ESC signal leads on MAIN OUT 1-4 (were wrongly on AUX at first). Quad-X: 1 FR CCW, 2 RL CCW, 3 FL CW, 4 RR CW
- Motor test letters = positions clockwise from front-right: A=m1 FR, B=m4 RR, C=m2 RL, D=m3 FL
- Order and rotation of all 4 motors verified correct (after swapping phases on the rear-right motor)
- ESC calibration done (ESC_CALIBRATION=3 + full power cycle); stutter at 10% gone
- FRAME_CLASS=1, FRAME_TYPE=1, BRD_SAFETY_DEFLT=0 (outputs live from boot; safety switch with LED fitted)
- PM voltage and current sensing work (11.82 V, 0.11 A idle)
- Only pre-arm failure: "RC not found"
- Accel IMU1 calibrated, level done. IMU2 scales = 0 and mag "not present" -> internal LSM303D likely dead/disabled.
  An external GPS/compass module is needed. RC endpoints are placeholder 1000/2000.

## Safety rules (non-negotiable)
- Props OFF for all bench tests. Before running ANY command that spins motors, arms, or writes a parameter,
  ask me to confirm props are off and wait for my answer.
- Never disable ARMING_CHECK or the RC pre-arm to get around missing RC.
- Never put battery voltage on the servo rail.
- Dump params before and after any parameter write.

## Plan (in order)
1. Confirm the Fedora connection: python -m tools.health_check (battery + USB). Record the firmware version.
2. Single-motor test on Fedora: python -m tools.motor_test. Then commit the logs.
3. Write tools/param_dump.py and take a baseline dump into params/. Commit.
4. Receiver: check the wiring PPM/CH1 -> RCIN, bind, PPM output, read RC_CHANNELS live, RC calibration.
5. All 4 motors together: arm via the transmitter, props off, disarm from the sticks.
6. Wireless: RC first; telemetry radio (SiK on TELEM1) only if we get one.
7. GPS/compass module, compass calibration, then camera.
8. Fix the README hardware table, update CHANGELOG.md, tag v0.1.
