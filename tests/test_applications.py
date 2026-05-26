import pytest
from app.models.applications import Application


def test_application_notes_too_long():
    with pytest.raises(ValueError, match="Notes cannot exceed 150 characters."):
        Application(notes="x" * 151)


def test_application_notes_within_limit():
    try:
        app = Application(notes="x" * 150)
        assert app.notes == "x" * 150
    except ValueError:
        pytest.fail("Unexpected ValueError raised")
