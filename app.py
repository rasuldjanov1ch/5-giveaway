import os
from flask import Flask, jsonify
from mqtt_service import SensorStore

app = Flask(__name__)
sensor_store = SensorStore()


@app.route("/")
def index():
    return "<h1>IoT Monitoring Dashboard (Starter)</h1>"


@app.route("/api/sensors")
def api_sensors():
    return jsonify(sensor_store.get_snapshot())


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")))
