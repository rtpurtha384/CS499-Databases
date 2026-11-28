# Automated tests for the read_paginated method of the AnimalShelter class, which retrieves documents from a MongoDB collection based on a query with pagination support. 
# The tests cover various scenarios, including sorting, filtering, pagination, and error handling.
from copy import deepcopy
from unittest.mock import MagicMock
import pytest
from bson import ObjectId
from pymongo.errors import PyMongoError
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError, DatabaseOperationError)

@pytest.fixture
def db():

    instance = AnimalShelter.__new__(
        AnimalShelter
    )

    instance.collection = MagicMock()

    return instance


@pytest.fixture
def records():

    return [
        {
            "_id": ObjectId(),
            "animal_type": "Dog",
            "breed": "German Shepherd",
            "age_upon_outcome_in_weeks": 52
        }
        for _ in range(10)
    ]


def configure_cursor(db, records, total=25):

    cursor = MagicMock()

    db.collection.count_documents.return_value = total

    db.collection.find.return_value = cursor

    cursor.sort.return_value = cursor

    cursor.skip.return_value = cursor

    cursor.limit.return_value = cursor

    cursor.__iter__.return_value = iter(records)

    return cursor


@pytest.mark.parametrize(
    "sort, expected",
    [
        (None, ("_id", 1)),
        ([("_id", 1)], ("_id", 1)),
        ([("_id", -1)], ("_id", -1))
    ]
)
def test_single_field_sorting(
    db,
    records,
    sort,
    expected
):

    cursor = configure_cursor(db, records)

    result = db.read_paginated({}, sort=sort)

    cursor.sort.assert_called_once_with(*expected)

    assert result["records"] == records


@pytest.mark.parametrize(
    "sort, expected",
    [
        (
            [("breed", 1)],
            [("breed", 1), ("_id", 1)]
        ),
        (
            [("breed", -1)],
            [("breed", -1), ("_id", 1)]
        ),
        (
            [("age_upon_outcome_in_weeks", -1)],
            [
                ("age_upon_outcome_in_weeks", -1),
                ("_id", 1)
            ]
        ),
        (
            [("animal_type", 1), ("breed", -1)],
            [
                ("animal_type", 1),
                ("breed", -1),
                ("_id", 1)
            ]
        ),
        (
            [("breed", 1), ("_id", -1)],
            [("breed", 1), ("_id", -1)]
        ),
        (
            [
                ("animal_type", 1),
                ("breed", 1),
                ("name", -1)
            ],
            [
                ("animal_type", 1),
                ("breed", 1),
                ("name", -1),
                ("_id", 1)
            ]
        )
    ]
)
def test_multiple_field_sorting(
    db,
    records,
    sort,
    expected
):

    cursor = configure_cursor(db, records)

    result = db.read_paginated({}, sort=sort)

    cursor.sort.assert_called_once_with(expected)

    assert result["records"] == records


@pytest.mark.parametrize(
    "base, additional, expected",
    [
        ({}, None, {}),
        ({}, {}, {}),
        (
            {"animal_type": "Dog"},
            None,
            {"animal_type": "Dog"}
        ),
        (
            {"animal_type": "Dog"},
            {},
            {"animal_type": "Dog"}
        ),
        (
            {},
            {"animal_type": "Dog"},
            {"animal_type": "Dog"}
        ),
        (
            {"animal_type": "Dog"},
            {"breed": "German Shepherd"},
            {
                "$and": [
                    {"animal_type": "Dog"},
                    {"breed": "German Shepherd"}
                ]
            }
        ),
        (
            {"animal_type": "Dog"},
            {"animal_type": "Cat"},
            {
                "$and": [
                    {"animal_type": "Dog"},
                    {"animal_type": "Cat"}
                ]
            }
        ),
        (
            {
                "age_upon_outcome_in_weeks": {
                    "$gte": 26,
                    "$lte": 156
                }
            },
            {
                "age_upon_outcome_in_weeks": {
                    "$gte": 52
                }
            },
            {
                "$and": [
                    {
                        "age_upon_outcome_in_weeks": {
                            "$gte": 26,
                            "$lte": 156
                        }
                    },
                    {
                        "age_upon_outcome_in_weeks": {
                            "$gte": 52
                        }
                    }
                ]
            }
        )
    ]
)
def test_composed_query_used_for_count_and_find(
    db,
    records,
    base,
    additional,
    expected
):

    configure_cursor(db, records)

    db.read_paginated(
        base,
        additional_filter=additional
    )

    db.collection.count_documents.assert_called_once_with(
        expected
    )

    db.collection.find.assert_called_once_with(
        expected
    )


def test_additional_filter_regression(db, records):

    configure_cursor(
        db,
        records,
        total=5589
    )

    result = db.read_paginated(
        {},
        additional_filter={
            "animal_type": "Dog"
        }
    )

    expected_query = {
        "animal_type": "Dog"
    }

    db.collection.count_documents.assert_called_once_with(
        expected_query
    )

    db.collection.find.assert_called_once_with(
        expected_query
    )

    assert result["total_records"] == 5589

    assert result["total_pages"] == 559

    assert result["records"] == records


def test_combined_sort_filter_and_pagination(
    db,
    records
):

    cursor = configure_cursor(
        db,
        records,
        total=35
    )

    result = db.read_paginated(
        {"animal_type": "Dog"},
        page=2,
        page_size=10,
        sort=[
            ("age_upon_outcome_in_weeks", -1)
        ],
        additional_filter={
            "breed": "German Shepherd"
        }
    )

    expected_query = {
        "$and": [
            {"animal_type": "Dog"},
            {"breed": "German Shepherd"}
        ]
    }

    db.collection.count_documents.assert_called_once_with(
        expected_query
    )

    db.collection.find.assert_called_once_with(
        expected_query
    )

    cursor.sort.assert_called_once_with([
        ("age_upon_outcome_in_weeks", -1),
        ("_id", 1)
    ])

    cursor.skip.assert_called_once_with(10)

    cursor.limit.assert_called_once_with(10)

    assert result["records"] == records

    assert result["page"] == 2

    assert result["page_size"] == 10

    assert result["total_records"] == 35

    assert result["total_pages"] == 4

    assert result["has_previous"] is True

    assert result["has_next"] is True


def test_combined_query_empty_results(db):

    db.collection.count_documents.return_value = 0

    result = db.read_paginated(
        {"animal_type": "Dog"},
        additional_filter={
            "animal_type": "Cat"
        }
    )

    db.collection.count_documents.assert_called_once_with({
        "$and": [
            {"animal_type": "Dog"},
            {"animal_type": "Cat"}
        ]
    })

    db.collection.find.assert_not_called()

    assert result["records"] == []

    assert result["total_records"] == 0

    assert result["total_pages"] == 0

    assert result["has_next"] is False

    assert result["has_previous"] is False


def test_combined_query_out_of_range_page(db):

    db.collection.count_documents.return_value = 5

    result = db.read_paginated(
        {},
        page=2,
        page_size=10,
        additional_filter={
            "animal_type": "Dog"
        }
    )

    db.collection.find.assert_not_called()

    assert result["records"] == []

    assert result["total_records"] == 5

    assert result["total_pages"] == 1


@pytest.mark.parametrize(
    "sort",
    [
        [],
        {},
        "breed",
        [("unknown_field", 1)],
        [("breed", True)],
        [("breed", 0)],
        [("breed", 1), ("breed", -1)]
    ]
)
def test_invalid_sort_rejected_before_database_access(
    db,
    sort
):

    with pytest.raises(DatabaseValidationError):

        db.read_paginated({}, sort=sort)

    db.collection.count_documents.assert_not_called()

    db.collection.find.assert_not_called()


@pytest.mark.parametrize(
    "additional_filter",
    [
        [],
        "animal_type",
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"$and": [{"animal_type": "Dog"}]},
        {"$or": [{"animal_type": "Dog"}]},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$in": []}}
    ]
)
def test_invalid_filter_rejected_before_database_access(
    db,
    additional_filter
):

    with pytest.raises(DatabaseValidationError):

        db.read_paginated(
            {},
            additional_filter=additional_filter
        )

    db.collection.count_documents.assert_not_called()

    db.collection.find.assert_not_called()


def test_retrieval_preserves_caller_owned_inputs(
    db,
    records
):

    configure_cursor(db, records)

    base = {
        "breed": {
            "$in": [
                "German Shepherd",
                "Rottweiler"
            ]
        }
    }

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    sort = [["breed", 1]]

    original_base = deepcopy(base)

    original_additional = deepcopy(additional)

    original_sort = deepcopy(sort)

    db.read_paginated(
        base,
        sort=sort,
        additional_filter=additional
    )

    assert base == original_base

    assert additional == original_additional

    assert sort == original_sort


@pytest.mark.parametrize(
    "operation",
    [
        "count",
        "find",
        "sort",
        "skip",
        "limit",
        "iteration"
    ]
)
def test_sorted_filtered_database_errors(
    db,
    records,
    operation
):

    cursor = configure_cursor(db, records)

    error = PyMongoError(
        "Sensitive internal database error"
    )

    if operation == "count":

        db.collection.count_documents.side_effect = error

    elif operation == "find":

        db.collection.find.side_effect = error

    elif operation == "sort":

        cursor.sort.side_effect = error

    elif operation == "skip":

        cursor.skip.side_effect = error

    elif operation == "limit":

        cursor.limit.side_effect = error

    else:

        cursor.__iter__.side_effect = error

    with pytest.raises(DatabaseOperationError) as exc:

        db.read_paginated(
            {"animal_type": "Dog"},
            sort=[("breed", 1)],
            additional_filter={
                "breed": "German Shepherd"
            }
        )

    assert str(exc.value) == (
        "Unable to retrieve paginated animal records."
    )

    assert "Sensitive" not in str(exc.value)

    assert exc.value.__suppress_context__ is True