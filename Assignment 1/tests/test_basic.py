from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

SAMPLE_SPEC = {
    "openapi": "3.0.0",
    "info": {"title": "Sample API", "version": "1.0"},
    "components": {
        "schemas": {
            "User": {
                "type": "object",
                "properties": {"id": {"type": "integer"}, "email": {"type": "string"}},
            }
        }
    },
    "paths": {
        "/users": {
            "get": {
                "summary": "List users",
                "responses": {"200": {"description": "OK"}},
            }
        }
    },
}

MOCK_LLM_OUTPUT = {
    "summary": "Lists all users.",
    "headers": {"required": [], "optional": []},
    "sample_request": None,
    "sample_response": {"status": 200, "body": {"users": []}},
    "error_scenarios": [{"status": 500, "reason": "Server error", "body": {"error": "internal"}}],
}


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_upload_and_list_endpoints():
    resp = client.post("/spec/upload", json=SAMPLE_SPEC)
    assert resp.status_code == 200
    data = resp.json()
    assert data["endpoint_count"] == 1
    spec_id = data["spec_id"]

    resp2 = client.get(f"/spec/{spec_id}/endpoints")
    assert resp2.status_code == 200
    assert resp2.json()[0]["path"] == "/users"


def test_upload_invalid_json_body():
    resp = client.post("/spec/upload", content=b"not json", headers={"Content-Type": "application/json"})
    assert resp.status_code == 400


def test_upload_spec_missing_paths():
    resp = client.post("/spec/upload", json={"info": {"title": "x"}})
    assert resp.status_code == 422


def test_generate_unknown_spec_id():
    resp = client.post("/generate", json={"spec_id": "does-not-exist", "path": "/users", "method": "GET"})
    assert resp.status_code == 404


def test_generate_success_mocked():
    upload_resp = client.post("/spec/upload", json=SAMPLE_SPEC)
    spec_id = upload_resp.json()["spec_id"]

    with patch("app.routers.generate.generate_docs_for_endpoint", return_value=MOCK_LLM_OUTPUT):
        resp = client.post("/generate", json={"spec_id": spec_id, "path": "/users", "method": "GET"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["summary"] == "Lists all users."
    assert body["sample_response"]["status"] == 200
    assert len(body["error_scenarios"]) == 1


def test_generate_unknown_endpoint():
    upload_resp = client.post("/spec/upload", json=SAMPLE_SPEC)
    spec_id = upload_resp.json()["spec_id"]

    resp = client.post("/generate", json={"spec_id": spec_id, "path": "/does-not-exist", "method": "GET"})
    assert resp.status_code == 404
