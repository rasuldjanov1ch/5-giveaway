from app import app


def test_index_route():
    resp = app.test_client().get("/")
    assert resp.status_code == 200


def test_api_sensors_route():
    resp = app.test_client().get("/api/sensors")
    assert resp.status_code == 200
    assert resp.is_json