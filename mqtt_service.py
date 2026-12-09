import copy
import json
import os
import threading
from datetime import datetime, timezone
from typing import Any

import paho.mqtt.client as mqtt

MQTT_BROKER = os.getenv("MQTT_BROKER", "192.168.232.253")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))

TOPICS: dict[str, dict[str, Any]] = {
    "arduino/thermo": {
        "label": "Thermometer & Humidity",
        "units": {"temperature": "°C", "humidity": "%"},
    },
    "arduino/distance": {
        "label": "Distance",
        "units": {"distance": "cm", "value": "cm"},
    },
    "arduino/knob": {
        "label": "Knob",
        "units": {},
    },
    "arduino/movement": {
        "label": "Movement (IMU)",
        "units": {"x": "g", "y": "g", "z": "g", "roll": "°", "pitch": "°", "yaw": "°"},
    },
    "arduino/buttons": {
        "label": "Buttons",
        "units": {},
    },
}


def _reject_invalid_json_constant(constant: str) -> Any:
    raise ValueError(f"Invalid JSON constant: {constant}")


def parse_payload(raw_payload: bytes | str) -> Any:
    """Decode and validate an incoming MQTT payload as JSON."""
    if isinstance(raw_payload, bytes):
        text = raw_payload.decode("utf-8").strip()
    elif isinstance(raw_payload, str):
        text = raw_payload.strip()
    else:
        raise ValueError("Payload must be bytes or str")

    if not text:
        raise ValueError("Empty payload")

    return json.loads(text, parse_constant=_reject_invalid_json_constant)


class SensorStore:
    """Thread-safe in-memory storage for Arduino MQTT sensor readings."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._connected = False
        self._last_error: str | None = None
        self._invalid_messages = 0
        self._sensors: dict[str, dict[str, Any]] = {
            topic: {
                "topic": topic,
                "label": meta["label"],
                "units": meta["units"],
                "value": None,
                "updated_at": None,
            }
            for topic, meta in TOPICS.items()
        }

    def set_connection_status(
        self, connected: bool, error: str | None = None
    ) -> None:
        with self._lock:
            self._connected = connected
            self._last_error = error

    def process_message(self, topic: str, raw_payload: bytes | str) -> bool:
        """Validate and store a sensor message. Returns False if ignored/invalid."""
        if topic not in TOPICS:
            return False

        try:
            parsed = parse_payload(raw_payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            with self._lock:
                self._invalid_messages += 1
                self._last_error = f"Malformed message on {topic}: {exc}"
            return False

        timestamp = datetime.now(timezone.utc).isoformat()
        with self._lock:
            self._sensors[topic]["value"] = parsed
            self._sensors[topic]["updated_at"] = timestamp
        return True

    def get_snapshot(self) -> dict[str, Any]:
        """Return a thread-safe snapshot of connection status and sensor data."""
        with self._lock:
            return {
                "mqtt": {
                    "connected": self._connected,
                    "broker": MQTT_BROKER,
                    "port": MQTT_PORT,
                    "last_error": self._last_error,
                    "invalid_messages": self._invalid_messages,
                },
                "sensors": copy.deepcopy(self._sensors),
            }


class MqttManager:
    """Manages background MQTT client connection, subscriptions, and reconnects."""

    def __init__(
        self,
        store: SensorStore,
        broker: str = MQTT_BROKER,
        port: int = MQTT_PORT,
    ) -> None:
        self.store = store
        self.broker = broker
        self.port = port
        self._client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2
        )
        self._client.on_connect = self._on_connect
        self._client.on_disconnect = self._on_disconnect
        self._client.on_message = self._on_message
        self._client.reconnect_delay_set(min_delay=1, max_delay=30)
        self._started = False

    def _on_connect(
        self,
        client: mqtt.Client,
        userdata: Any,
        flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        is_ok = (
            reason_code == 0
            if isinstance(reason_code, int)
            else not reason_code.is_failure
        )
        if is_ok:
            self.store.set_connection_status(True, None)
            for topic in TOPICS:
                client.subscribe(topic)
        else:
            self.store.set_connection_status(
                False, f"Connection failed: {reason_code}"
            )

    def _on_disconnect(
        self,
        client: mqtt.Client,
        userdata: Any,
        disconnect_flags: Any,
        reason_code: Any,
        properties: Any,
    ) -> None:
        self.store.set_connection_status(
            False, f"Disconnected (reason: {reason_code})"
        )

    def _on_message(
        self,
        client: mqtt.Client,
        userdata: Any,
        msg: mqtt.MQTTMessage,
    ) -> None:
        self.store.process_message(msg.topic, msg.payload)

    def start(self) -> None:
        if self._started:
            return
        self._started = True
        try:
            self._client.connect_async(self.broker, self.port, keepalive=60)
            self._client.loop_start()
        except OSError as exc:
            self.store.set_connection_status(False, f"Connect error: {exc}")

    def stop(self) -> None:
        if not self._started:
            return
        self._client.loop_stop()
        self._client.disconnect()
        self._started = False