from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_application_notes_length_exceeded():
    response = client.post("/applications/", json={"company": "Test Company", "role": "Test Role", "notes": "a" * 151})
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}

def test_create_application_valid_notes_length():
    response = client.post("/applications/", json={"company": "Test Company", "role": "Test Role", "notes": "a" * 150})
    assert response.status_code == 200
    assert response.json() == {"message": "Application created successfully"}
