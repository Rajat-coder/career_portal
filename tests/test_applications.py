from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_notes_length_exceeds_limit():
    response = client.post(
        "/applications",
        json={"notes": "a" * 151}
    )
    assert response.status_code == 422
    assert "Notes cannot exceed 150 characters." in response.text

def test_notes_length_within_limit():
    response = client.post(
        "/applications",
        json={"notes": "a" * 150}
    )
    assert response.status_code == 200
