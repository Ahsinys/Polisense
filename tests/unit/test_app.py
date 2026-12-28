from backend.app import create_app


def test_health_endpoint():
    client = create_app({"TESTING": True}).test_client()
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.get_json() == {"status": "ok"}
