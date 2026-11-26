# Automated tests for field validation in the AnimalShelter class
import pytest

from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


def test_supported_field_definitions():
    """Verify the supported database schema definitions."""

    assert len(AnimalShelter.ALLOWED_FIELDS) == 17
    assert len(AnimalShelter.WRITABLE_FIELDS) == 16
    assert len(AnimalShelter.NULLABLE_FIELDS) == 3

    assert "_id" in AnimalShelter.ALLOWED_FIELDS
    assert "_id" not in AnimalShelter.WRITABLE_FIELDS

    assert AnimalShelter.NULLABLE_FIELDS.issubset(
        AnimalShelter.WRITABLE_FIELDS
    )


@pytest.mark.parametrize(
    "field,value,for_write",
    [
        ("animal_type", "Dog", True),
        ("breed", "German Shepherd", True),
        ("animal_id", "A123456", True),
        ("1", 100, True),
        ("age_upon_outcome_in_weeks", 52, True),
        ("age_upon_outcome_in_weeks", 52.5, True),
        ("location_lat", 30.75, True),
        ("location_long", -97.48, True),
        ("name", None, True),
        ("outcome_subtype", None, True),
        ("outcome_type", None, True),
        ("_id", ObjectId(), False),
        ("age_upon_outcome_in_weeks", -7.0, False),
        ("location_lat", 100, False),
        ("location_long", -200, False),
        ("location_lat", -90, True),
        ("location_lat", 90, True),
        ("location_long", -180, True),
        ("location_long", 180, True),
        ("age_upon_outcome_in_weeks", 0, True),
        ("name", "x" * 1024, True),
        ("name", "Caf\u00e9", True),
        ("1", 2**63 - 1, True),
        ("1", 0, True)
    ]
)
def test_valid_field_values(field, value, for_write):
    """Verify that supported field values are accepted."""

    AnimalShelter._validate_field_value(
        field,
        value,
        for_write=for_write
    )


@pytest.mark.parametrize(
    "field,value,for_write",
    [
        ("invalid_field", "Dog", False),
        ("$where", "return true", False),
        ("animal_type.value", "Dog", False),
        ("animal_type", 123, True),
        ("age_upon_outcome_in_weeks", "52", True),
        ("age_upon_outcome_in_weeks", True, True),
        ("1", False, True),
        ("1", 1.5, True),
        ("1", 2**63, True),
        ("1", -(2**63) - 1, False),
        ("1", -1, True),
        ("age_upon_outcome_in_weeks", -7, True),
        ("location_lat", 91, True),
        ("location_lat", -91, True),
        ("location_long", 181, True),
        ("location_long", -181, True),
        ("location_lat", float("nan"), True),
        ("location_long", float("inf"), True),
        ("age_upon_outcome_in_weeks", float("-inf"), True),
        ("animal_type", None, True),
        ("animal_type", "", True),
        ("breed", "   ", True),
        ("name", "x" * 1025, True),
        ("_id", "invalid", False),
        ("_id", ObjectId(), True),
        ("animal_type", {"$ne": "Dog"}, False),
        ("animal_type", ["Dog", "Cat"], False),
        ("name", "\ud800", True),
        ("name", "\ud800", False),
        ("age_upon_outcome_in_weeks", 2**63, True)
    ]
)
def test_invalid_field_values(field, value, for_write):
    """Verify that unsupported field values are rejected."""

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._validate_field_value(
            field,
            value,
            for_write=for_write
        )