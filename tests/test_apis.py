from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_application_notes_too_long():
    response = client.post(
        "/applications",
        json={
            "id": "123",
            "company": "Test Company",
            "role": "Developer",
            "status": "applied",
            "applied_date": "2026-05-26T12:00:00Z",
            "notes": "a" * 151
        }
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}
