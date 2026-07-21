from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_search_validation_returns_standard_error_envelope():
    response = client.get("/api/v1/search", params={"q": "x"})
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["request_id"]


def test_request_id_is_echoed_for_successful_requests():
    request_id = "contract-test-request"
    response = client.get("/", headers={"x-request-id": request_id})
    assert response.status_code == 200
    assert response.headers["x-request-id"] == request_id
