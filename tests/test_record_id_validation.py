# Automated tests for the _validate_record_id method in the AnimalShelter class
import pytest
from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


RECORD_ID = ObjectId("507f1f77bcf86cd799439011")


@pytest.mark.parametrize(
    "value",
    [
        RECORD_ID,
        str(RECORD_ID),
        str(RECORD_ID).upper(),
        "507F1f77BCf86cd799439011"
    ],
    ids=[
        "object_id",
        "lowercase_hex",
        "uppercase_hex",
        "mixed_case_hex"
    ]
)
def test_valid_record_identifier(value):

    result = AnimalShelter._validate_record_id(value)

    assert isinstance(result, ObjectId)
    assert result == RECORD_ID


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "   ",
        "A123456",
        "a" * 23,
        "a" * 25,
        "g" * 24,
        " " + str(RECORD_ID),
        str(RECORD_ID) + " ",
        123456,
        True,
        123.45,
        {},
        {"animal_type": "Dog"},
        {"_id": RECORD_ID},
        [],
        [str(RECORD_ID)],
        b"123456789012",
        "$where",
        {"$ne": None}
    ],
    ids=[
        "none",
        "empty_string",
        "whitespace",
        "animal_id",
        "too_short",
        "too_long",
        "invalid_hex",
        "leading_whitespace",
        "trailing_whitespace",
        "integer",
        "boolean",
        "float",
        "empty_dictionary",
        "general_query",
        "object_id_query",
        "empty_list",
        "identifier_list",
        "raw_bytes",
        "operator_string",
        "operator_dictionary"
    ]
)
def test_invalid_record_identifier(value):

    with pytest.raises(DatabaseValidationError) as error:
        AnimalShelter._validate_record_id(value)

    assert str(error.value) == (
        "A valid MongoDB ObjectId or "
        "24-character hexadecimal identifier is required."
    )