import os
import threading
from typing import Any

MQTT_BROKER = os.getenv("MQTT_BROKER", "192.168.232.253")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
TOPICS = [
    "arduino/thermo",
    "arduino/distance",
    "arduino/knob",
    "arduino/movement",
    "arduino/buttons",
]


class SensorStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._connected = False
        self._sensors: dict[str, Any] = {t: None for t in TOPICS}

    def get_snapshot(self) -> dict[str, Any]:
        with self._lock:
            return {
                "mqtt": {"connected": self._connected, "broker": MQTT_BROKER, "port": MQTT_PORT},
                "sensors": dict(self._sensors),
            }