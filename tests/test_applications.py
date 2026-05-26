import pytest
from app.models.applications import Application

def test_application_notes_validation():
    application = Application(notes="a" * 151)
    with pytest.raises(ValueError, match="Notes cannot exceed 150 characters."):
        application.validate_notes()