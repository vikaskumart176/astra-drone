# Astra Drone

Quadcopter build and bring-up for Astra. Pixhawk 1 (ArduCopter), controlled and tested over MAVLink with pymavlink.

Full documentation coming in the next commits.

## Quick start

First time on a machine:

```bash
git clone https://github.com/vikaskumart176/astra-drone.git ~/astra/astra-drone
cd ~/astra/astra-drone
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
echo "alias drone='cd ~/astra/astra-drone && source .venv/bin/activate'" >> ~/.bashrc
source ~/.bashrc
```

Every new terminal after that:

```bash
drone
```
