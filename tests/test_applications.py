import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture
def valid_application_data():
    return {
        "company": "Test Company",
        "role": "Developer",
        "status": "applied",
        "applied_date": "2026-05-26T12:00:00Z",
        "notes": "This is a valid note."
    }

@pytest.fixture
def invalid_application_data():
    return {
        "company": "Test Company",
        "role": "Developer",
        "status": "applied",
        "applied_date": "2026-05-26T12:00:00Z",
        "notes": "This note is way too long. " * 10
    }


def test_create_application_valid(valid_application_data):
    response = client.post("/applications/", json=valid_application_data)
    assert response.status_code == 200
    assert response.json() == {"message": "Application created successfully"}


def test_create_application_invalid(invalid_application_data):
    response = client.post("/applications/", json=invalid_application_data)
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}
