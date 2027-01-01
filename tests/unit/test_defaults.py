from backend.app import create_app


def test_defaults_have_values_source_and_unit():
    body = create_app({"TESTING": True}).test_client().get("/api/defaults").get_json()
    assert body["transport_rs"] > 0 and body["food_rs"] > 0
    assert "2024-25" in body["survey"]
    assert "month" in body["unit"]
