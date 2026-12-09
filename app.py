import os
from flask import Flask, Response, jsonify

from mqtt_service import MqttManager, SensorStore

app = Flask(__name__)
sensor_store = SensorStore()
mqtt_manager = MqttManager(sensor_store)

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Arduino IoT Monitoring Dashboard</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background: #0f172a;
            color: #e2e8f0;
            margin: 0;
            padding: 24px;
        }
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
            margin-bottom: 16px;
            padding-bottom: 16px;
            border-bottom: 1px solid #334155;
        }
        .badge {
            padding: 8px 14px;
            border-radius: 999px;
            font-weight: bold;
            font-size: 14px;
        }
        .connected { background: #14532d; color: #86efac; }
        .disconnected { background: #7f1d1d; color: #fca5a5; }
        .meta { color: #94a3b8; font-size: 14px; margin-bottom: 20px; }
        .grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
            gap: 16px;
        }
        .card {
            background: #1e293b;
            border: 1px solid #334155;
            border-radius: 12px;
            padding: 18px;
        }
        .topic { color: #38bdf8; font-size: 12px; font-family: monospace; margin-bottom: 6px; }
        .label { font-size: 18px; font-weight: bold; margin-bottom: 12px; }
        .kv-row {
            display: flex;
            justify-content: space-between;
            padding: 6px 0;
            border-bottom: 1px solid #334155;
            font-size: 15px;
        }
        .kv-row:last-child { border-bottom: none; }
        .kv-key { color: #94a3b8; }
        .kv-val { font-weight: bold; color: #f8fafc; }
        .waiting { color: #64748b; font-size: 15px; padding: 12px 0; }
        .timestamp { color: #94a3b8; font-size: 12px; margin-top: 12px; }
    </style>
</head>
<body>
    <div class="header">
        <h1>Real-Time IoT Monitoring Dashboard</h1>
        <div id="mqtt-status" class="badge disconnected">MQTT: Disconnected</div>
    </div>
    <div id="mqtt-meta" class="meta">Loading broker status...</div>
    <div id="sensor-grid" class="grid"></div>

    <script>
        function renderValue(container, value, units) {
            container.innerHTML = '';
            if (value === null || value === undefined) {
                const msg = document.createElement('div');
                msg.className = 'waiting';
                msg.textContent = 'No sensor data yet';
                container.appendChild(msg);
                return;
            }
            if (typeof value === 'object' && !Array.isArray(value)) {
                for (const [key, val] of Object.entries(value)) {
                    const row = document.createElement('div');
                    row.className = 'kv-row';
                    const kEl = document.createElement('span');
                    kEl.className = 'kv-key';
                    kEl.textContent = key;
                    const vEl = document.createElement('span');
                    vEl.className = 'kv-val';
                    const unit = (units && units[key]) ? ` ${units[key]}` : '';
                    vEl.textContent = `${val}${unit}`;
                    row.appendChild(kEl);
                    row.appendChild(vEl);
                    container.appendChild(row);
                }
                return;
            }
            const single = document.createElement('div');
            single.className = 'kv-val';
            single.textContent = String(value);
            container.appendChild(single);
        }

        async function refreshDashboard() {
            try {
                const response = await fetch('/api/sensors');
                if (!response.ok) return;
                const data = await response.json();

                const statusEl = document.getElementById('mqtt-status');
                statusEl.textContent = data.mqtt.connected ? 'MQTT: Connected' : 'MQTT: Disconnected';
                statusEl.className = 'badge ' + (data.mqtt.connected ? 'connected' : 'disconnected');

                const errPart = data.mqtt.last_error ? ` | Note: ${data.mqtt.last_error}` : '';
                document.getElementById('mqtt-meta').textContent =
                    `Broker: ${data.mqtt.broker}:${data.mqtt.port} | Invalid messages: ${data.mqtt.invalid_messages}${errPart}`;

                const grid = document.getElementById('sensor-grid');
                grid.innerHTML = '';

                for (const sensor of Object.values(data.sensors)) {
                    const card = document.createElement('div');
                    card.className = 'card';

                    const topicEl = document.createElement('div');
                    topicEl.className = 'topic';
                    topicEl.textContent = sensor.topic;

                    const labelEl = document.createElement('div');
                    labelEl.className = 'label';
                    labelEl.textContent = sensor.label;

                    const bodyEl = document.createElement('div');
                    renderValue(bodyEl, sensor.value, sensor.units);

                    const tsEl = document.createElement('div');
                    tsEl.className = 'timestamp';
                    tsEl.textContent = `Updated: ${sensor.updated_at || 'Never'}`;

                    card.appendChild(topicEl);
                    card.appendChild(labelEl);
                    card.appendChild(bodyEl);
                    card.appendChild(tsEl);
                    grid.appendChild(card);
                }
            } catch (err) {
                console.error('Dashboard update failed:', err);
            }
        }

        refreshDashboard();
        setInterval(refreshDashboard, 1000);
    </script>
</body>
</html>
"""


@app.route("/")
def index() -> str:
    return HTML_PAGE


@app.route("/api/sensors")
def api_sensors() -> Response:
    return jsonify(sensor_store.get_snapshot())


if __name__ == "__main__":
    mqtt_manager.start()
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)
