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
        "jd_text": "Job description here",
        "source_url": "http://example.com",
        "resume_version": "v1",
        "notes": "This is a valid note."
    }

@pytest.fixture

def invalid_application_data():
    return {
        "company": "Test Company",
        "role": "Developer",
        "status": "applied",
        "jd_text": "Job description here",
        "source_url": "http://example.com",
        "resume_version": "v1",
        "notes": "This note exceeds the maximum allowed length of 150 characters. " * 3
    }


def test_create_application_success(valid_application_data):
    response = client.post("/applications/create", json=valid_application_data)
    assert response.status_code == 200
    assert response.json()["notes"] == valid_application_data["notes"]


def test_create_application_notes_too_long(invalid_application_data):
    response = client.post("/applications/create", json=invalid_application_data)
    assert response.status_code == 400
    assert response.json()["detail"] == "Notes cannot exceed 150 characters."
