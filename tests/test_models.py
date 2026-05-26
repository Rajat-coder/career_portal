import pytest
from app.models.applications import Application


def test_application_notes_length():
    with pytest.raises(ValueError, match="Notes cannot exceed 150 characters."):
        Application(notes="a" * 151)

    # This should not raise an error
    app = Application(notes="a" * 150)
    assert app.notes == "a" * 150
