from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_application_notes_too_long():
    response = client.post(
        "/applications",
        json={
            "company": "Test Company",
            "role": "Developer",
            "notes": "x" * 151
        }
    )
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}
