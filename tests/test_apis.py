from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_create_application_notes_length_exceeded():
    response = client.post("/applications/create", json={"company": "Test Company", "role": "Test Role", "notes": "a" * 151})
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}


def test_update_application_notes_length_exceeded():
    # Assuming an application with id 'test-id' exists
    response = client.put("/applications/update/test-id", json={"notes": "a" * 151})
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}
