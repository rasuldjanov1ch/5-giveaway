from unittest.mock import MagicMock
import pytest

import app as app_module
from mqtt_service import MqttManager, SensorStore, TOPICS, parse_payload


@pytest.fixture
def store() -> SensorStore:
    return SensorStore()


class TestPayloadParsing:
    def test_parse_valid_json_bytes(self):
        data = parse_payload(b'{"temperature": 22.68, "humidity": 40.08}')
        assert data == {"temperature": 22.68, "humidity": 40.08}

    @pytest.mark.parametrize(
        "bad_payload",
        [
            b"",
            b"   ",
            b"{invalid json",
            b"not-json-at-all",
            b"NaN",
            b"Infinity",
            b"\xff\xfe",
        ],
    )
    def test_parse_invalid_payload_raises(self, bad_payload):
        with pytest.raises((ValueError, UnicodeDecodeError)):
            parse_payload(bad_payload)


class TestSensorStore:
    @pytest.mark.parametrize(
        ("topic", "payload", "expected"),
        [
            ("arduino/thermo", b'{"temperature": 23.5, "humidity": 41.2}', {"temperature": 23.5, "humidity": 41.2}),
            ("arduino/distance", b'{"distance": 15.4}', {"distance": 15.4}),
            ("arduino/knob", b'{"value": 512, "pressed": true}', {"value": 512, "pressed": True}),
            ("arduino/movement", b'{"x": 0.1, "y": 0.2, "z": 1.0, "roll": 1.0, "pitch": 2.0, "yaw": 0.0}', {"x": 0.1, "y": 0.2, "z": 1.0, "roll": 1.0, "pitch": 2.0, "yaw": 0.0}),
            ("arduino/buttons", b'{"A": false, "B": true, "C": false}', {"A": False, "B": True, "C": False}),
        ],
    )
    def test_process_valid_topics(self, store: SensorStore, topic: str, payload: bytes, expected: dict):
        accepted = store.process_message(topic, payload)
        assert accepted is True

        snapshot = store.get_snapshot()
        sensor = snapshot["sensors"][topic]
        assert sensor["value"] == expected
        assert sensor["updated_at"] is not None

    def test_reject_invalid_message_without_crashing(self, store: SensorStore):
        accepted = store.process_message("arduino/thermo", b"{corrupted")
        assert accepted is False

        snapshot = store.get_snapshot()
        assert snapshot["sensors"]["arduino/thermo"]["value"] is None
        assert snapshot["mqtt"]["invalid_messages"] == 1
        assert snapshot["mqtt"]["last_error"] is not None

    def test_ignore_unsupported_topic(self, store: SensorStore):
        accepted = store.process_message("arduino/unknown", b'{"value": 123}')
        assert accepted is False

        snapshot = store.get_snapshot()
        assert "arduino/unknown" not in snapshot["sensors"]
        assert len(snapshot["sensors"]) == len(TOPICS)

    def test_snapshot_returns_isolated_copy(self, store: SensorStore):
        store.process_message("arduino/knob", b'{"value": 10, "pressed": false}')
        snap = store.get_snapshot()
        snap["sensors"]["arduino/knob"]["value"]["value"] = 999

        fresh = store.get_snapshot()
        assert fresh["sensors"]["arduino/knob"]["value"]["value"] == 10


class TestMqttManagerOffline:
    def test_on_connect_subscribes_all_topics(self, store: SensorStore):
        manager = MqttManager(store)
        mock_client = MagicMock()

        manager._on_connect(mock_client, None, None, 0, None)

        assert store.get_snapshot()["mqtt"]["connected"] is True
        subscribed = [call.args[0] for call in mock_client.subscribe.call_args_list]
        assert set(subscribed) == set(TOPICS.keys())

    def test_on_disconnect_updates_status(self, store: SensorStore):
        manager = MqttManager(store)
        store.set_connection_status(True, None)

        manager._on_disconnect(MagicMock(), None, None, 1, None)

        mqtt_state = store.get_snapshot()["mqtt"]
        assert mqtt_state["connected"] is False
        assert mqtt_state["last_error"] is not None

    def test_on_message_forwards_to_store(self, store: SensorStore):
        manager = MqttManager(store)
        msg = MagicMock()
        msg.topic = "arduino/buttons"
        msg.payload = b'{"A": true, "B": false, "C": false}'

        manager._on_message(MagicMock(), None, msg)

        assert store.get_snapshot()["sensors"]["arduino/buttons"]["value"] == {
            "A": True,
            "B": False,
            "C": False,
        }


class TestFlaskApp:
    def test_index_available(self):
        resp = app_module.app.test_client().get("/")
        assert resp.status_code == 200
        assert b"Real-Time IoT Monitoring Dashboard" in resp.data

    def test_api_sensors_response_structure_and_updates(self, monkeypatch):
        isolated_store = SensorStore()
        isolated_store.set_connection_status(True, None)
        isolated_store.process_message("arduino/thermo", b'{"temperature": 25.0, "humidity": 50.0}')
        monkeypatch.setattr(app_module, "sensor_store", isolated_store)

        resp = app_module.app.test_client().get("/api/sensors")
        assert resp.status_code == 200
        assert resp.is_json

        data = resp.get_json()
        assert data["mqtt"]["connected"] is True
        assert set(data["sensors"].keys()) == set(TOPICS.keys())
        assert data["sensors"]["arduino/thermo"]["value"] == {
            "temperature": 25.0,
            "humidity": 50.0,
        }