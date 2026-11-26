# Automated tests for animal record create and update validation
from copy import deepcopy

import pytest

from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


BASE_RECORD = {
    "animal_id": "A123456",
    "animal_type": "Dog",
    "breed": "German Shepherd",
    "sex_upon_outcome": "Intact Male",
    "age_upon_outcome_in_weeks": 52
}


def test_required_create_fields():
    """Verify the minimum required fields for new records."""

    assert AnimalShelter.REQUIRED_CREATE_FIELDS == {
        "animal_id",
        "animal_type",
        "breed",
        "sex_upon_outcome",
        "age_upon_outcome_in_weeks"
    }

    assert AnimalShelter.REQUIRED_CREATE_FIELDS.issubset(
        AnimalShelter.WRITABLE_FIELDS
    )

    assert not AnimalShelter.REQUIRED_CREATE_FIELDS.intersection(
        AnimalShelter.NULLABLE_FIELDS
    )


@pytest.mark.parametrize(
    "data,require_complete",
    [
        (BASE_RECORD.copy(), True),

        ({**BASE_RECORD, "name": "Max"}, True),

        ({**BASE_RECORD, "name": None}, True),

        ({**BASE_RECORD, "outcome_subtype": None}, True),

        ({**BASE_RECORD, "outcome_type": None}, True),

        ({
            **BASE_RECORD,
            "location_lat": 30.75,
            "location_long": -97.48
        }, True),

        ({
            **BASE_RECORD,
            "age_upon_outcome_in_weeks": 0
        }, True),

        ({"name": "Max"}, False),

        ({
            "name": "Max",
            "breed": "German Shepherd Mix"
        }, False),

        ({"name": None}, False),

        ({"age_upon_outcome_in_weeks": 53.5}, False),

        ({"1": 100}, False),

        ({
            "location_lat": 30.75,
            "location_long": -97.48
        }, False),

        ({"name": "x" * 1024}, False),

        ({"name": "Caf\u00e9"}, False)
    ]
)
def test_valid_write_data(data, require_complete):
    """Verify that valid create and update data is accepted."""

    AnimalShelter._validate_write_data(
        data,
        require_complete=require_complete
    )


@pytest.mark.parametrize(
    "data,require_complete",
    [
        (None, False),

        ("Dog", False),

        (["Dog"], False),

        ({}, True),

        ({}, False),

        ({"name": "Max"}, True),

        ({"invalid_field": "Dog"}, False),

        ({123: "Dog"}, False),

        ({"name.first": "Max"}, False),

        ({"$set": {"name": "Max"}}, False),

        ({"$unset": {"name": ""}}, False),

        ({
            "$inc": {"age_upon_outcome_in_weeks": 1}
        }, False),

        ({"_id": ObjectId()}, False),

        ({**BASE_RECORD, "_id": ObjectId()}, True),

        ({"animal_type": 123}, False),

        ({"age_upon_outcome_in_weeks": "52"}, False),

        ({"age_upon_outcome_in_weeks": -7}, False),

        ({"location_lat": 91}, False),

        ({"location_long": -181}, False),

        ({"age_upon_outcome_in_weeks": True}, False),

        ({"animal_type": None}, False),

        ({**BASE_RECORD, "animal_id": ""}, True),

        ({**BASE_RECORD, "breed": "   "}, True),

        ({"name": "x" * 1025}, False),

        ({"name": {"$ne": "Max"}}, False),

        ({"name": ["Max", "Buddy"]}, False),

        ({"name": "\ud800"}, False)
    ]
)
def test_invalid_write_data(data, require_complete):
    """Verify that malformed create and update data is rejected."""

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._validate_write_data(
            data,
            require_complete=require_complete
        )


@pytest.mark.parametrize(
    "field",
    [
        "animal_id",
        "animal_type",
        "breed",
        "sex_upon_outcome",
        "age_upon_outcome_in_weeks"
    ]
)
def test_missing_required_create_field(field):
    """Verify that every required create field is enforced."""

    record = BASE_RECORD.copy()

    record.pop(field)

    with pytest.raises(
        DatabaseValidationError,
        match="Missing required animal record fields"
    ):

        AnimalShelter._validate_write_data(
            record,
            require_complete=True
        )


def test_write_validation_preserves_input():
    """Verify that validation does not modify supplied record data."""

    record = {
        **BASE_RECORD,
        "name": None
    }

    original_record = deepcopy(record)

    AnimalShelter._validate_write_data(
        record,
        require_complete=True
    )

    assert record == original_record