from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_application_with_long_notes():
    response = client.post(
        "/applications",
        json={"notes": "a" * 151}
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}

def test_create_application_with_valid_notes():
    response = client.post(
        "/applications",
        json={"notes": "a" * 150}
    )
    assert response.status_code == 200
