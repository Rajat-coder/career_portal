import pytest
from app.models.applications import Application

def test_application_notes_too_long():
    with pytest.raises(ValueError) as excinfo:
        Application(notes="a" * 151)
    assert str(excinfo.value) == "Notes cannot exceed 150 characters."
