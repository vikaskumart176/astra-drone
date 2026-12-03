import sys

from tools import common

POS = {
    "a": (1, "A front-right (expect CCW)"),
    "b": (2, "B rear-right  (expect CW)"),
    "c": (3, "C rear-left   (expect CCW)"),
    "d": (4, "D front-left  (expect CW)"),
}
RESULT = {0: "accepted", 1: "temporarily rejected", 2: "denied", 3: "unsupported", 4: "failed"}
MAX_PCT = 30


def stop_all(m):
    # A new motor test replaces the running one, so 0 % on every motor
    # stops whichever is spinning.
    for inst in (1, 2, 3, 4):
        common.motor_spin(m, inst, 0, 1)


common.start_log("motors")
print("PROPS OFF. Front = direction of the Pixhawk arrow.")
answer = input("Type 'yes' if all props are off: ").strip().lower()
common.note(answer)
if answer != "yes":
    sys.exit("aborted")

m = common.connect()
throttle, seconds = 10, 2

print("\na b c d   spin that position")
print("x         stop all")
print(f"t <pct>   throttle percent (1-{MAX_PCT})")
print("s <sec>   run time (1-10)")
print("e         exit (Ctrl-C also stops all motors)\n")

try:
    while True:
        try:
            cmd = input(f"[{throttle}% {seconds}s] > ").strip().lower()
        except EOFError:
            cmd = "e"
        common.note(cmd)

        if cmd == "e":
            break
        elif cmd == "x":
            stop_all(m)
            print("  stop sent")
        elif cmd.startswith("t "):
            try:
                val = int(cmd.split()[1])
            except (IndexError, ValueError):
                print("  need a number, e.g. t 15")
                continue
            if 1 <= val <= MAX_PCT:
                throttle = val
            else:
                print(f"  throttle must be 1-{MAX_PCT} on the bench")
        elif cmd.startswith("s "):
            try:
                val = int(cmd.split()[1])
            except (IndexError, ValueError):
                print("  need a number, e.g. s 3")
                continue
            if 1 <= val <= 10:
                seconds = val
            else:
                print("  time must be 1-10 s")
        elif cmd in POS:
            inst, label = POS[cmd]
            print(f"  spinning {label}")
            r = common.motor_spin(m, inst, throttle, seconds)
            print("  no ack" if r is None else f"  {RESULT.get(r, r)}")
        else:
            print("  ? a b c d / x / t <pct> / s <sec> / e")
except KeyboardInterrupt:
    print("\n  Ctrl-C")
    common.note("Ctrl-C")
finally:
    stop_all(m)
    print("  stop sent")

print("done")
