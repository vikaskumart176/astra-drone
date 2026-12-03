import os

PORT = os.environ.get("DRONE_PORT", "auto")
BAUD = int(os.environ.get("DRONE_BAUD", "115200"))

LOG_DIR = "logs"
PARAM_DIR = "params"
