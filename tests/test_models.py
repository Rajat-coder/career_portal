import pytest
from app.models.applications import Application

def test_application_notes_length():
    with pytest.raises(ValueError, match="Notes cannot exceed 150 characters."):
        Application(company="Test Company", role="Test Role", notes="a" * 151)

    # Test with valid notes length
    try:
        app = Application(company="Test Company", role="Test Role", notes="a" * 150)
        assert app.notes == "a" * 150
    except ValueError:
        pytest.fail("Unexpected ValueError raised")
