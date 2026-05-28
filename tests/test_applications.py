import pytest
from app.models.applications import Application
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_application_notes_length_model():
    application = Application(notes='a' * 151)
    with pytest.raises(ValueError, match='Notes cannot exceed 150 characters.'):
        application.validate_notes()


def test_application_notes_length_api():
    response = client.post('/applications', json={
        'company': 'Test Company',
        'role': 'Test Role',
        'notes': 'a' * 151
    })
    assert response.status_code == 400
    assert response.json() == {'detail': 'Notes cannot exceed 150 characters.'}
