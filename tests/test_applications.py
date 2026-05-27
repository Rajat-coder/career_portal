import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.fixture
def application_data():
    return {
        "company": "Test Company",
        "role": "Test Role",
        "notes": "This is a test note."
    }

@pytest.fixture
def long_notes_application_data():
    return {
        "company": "Test Company",
        "role": "Test Role",
        "notes": "x" * 151
    }

def test_create_application_with_valid_notes(application_data):
    response = client.post("/applications", json=application_data)
    assert response.status_code == 200
    assert response.json() == {"message": "Application created successfully"}

def test_create_application_with_long_notes(long_notes_application_data):
    response = client.post("/applications", json=long_notes_application_data)
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}

def test_update_application_with_valid_notes(application_data):
    application_id = "some-uuid"
    response = client.put(f"/applications/{application_id}", json=application_data)
    assert response.status_code == 200
    assert response.json() == {"message": "Application updated successfully"}

def test_update_application_with_long_notes(long_notes_application_data):
    application_id = "some-uuid"
    response = client.put(f"/applications/{application_id}", json=long_notes_application_data)
    assert response.status_code == 400
    assert response.json() == {"detail": "Notes cannot exceed 150 characters."}