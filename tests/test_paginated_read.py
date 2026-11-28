#Unit tests for paginated database retrieval
from copy import deepcopy
from unittest.mock import MagicMock
import pytest
from bson.objectid import ObjectId
from pymongo.errors import PyMongoError
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError, DatabaseOperationError)

# Create an AnimalShelter instance without connecting.
@pytest.fixture
def mock_db():

    db = AnimalShelter.__new__(AnimalShelter)
    db.collection = MagicMock()

    return db


# Create synthetic animal records for testing.
@pytest.fixture
def sample_records():

    return [
        {
            "_id": ObjectId(),
            "animal_id": f"TEST-{number}",
            "animal_type": "Dog",
            "breed": "German Shepherd"
        }
        for number in range(10)
    ]


# Configure a mocked MongoDB cursor.
def configure_cursor(db, records, total_records):

    db.collection.count_documents.return_value = (
        total_records
    )

    cursor = MagicMock()

    cursor.sort.return_value = cursor
    cursor.skip.return_value = cursor
    cursor.limit.return_value = cursor
    cursor.__iter__.return_value = iter(records)

    db.collection.find.return_value = cursor

    return cursor


# Verify default pagination behavior.
def test_default_paginated_read(
    mock_db,
    sample_records
):
    cursor = configure_cursor(
        mock_db,
        sample_records,
        100
    )

    result = mock_db.read_paginated({})

    assert result == {
        "records": sample_records,
        "page": 1,
        "page_size": 10,
        "total_records": 100,
        "total_pages": 10,
        "has_previous": False,
        "has_next": True
    }

    mock_db.collection.count_documents.assert_called_once_with({})
    mock_db.collection.find.assert_called_once_with({})

    cursor.sort.assert_called_once_with("_id", 1)
    cursor.skip.assert_called_once_with(0)
    cursor.limit.assert_called_once_with(10)


# Verify correct offset calculation for later pages.
def test_second_page_retrieval(
    mock_db,
    sample_records
):
    cursor = configure_cursor(
        mock_db,
        sample_records,
        100
    )

    result = mock_db.read_paginated({}, page=2)

    assert result["page"] == 2
    assert result["has_previous"] is True
    assert result["has_next"] is True

    cursor.skip.assert_called_once_with(10)


# Verify custom page sizes.
@pytest.mark.parametrize("page_size", [1, 5, 25, 50, 100])
def test_custom_page_sizes(
    mock_db,
    sample_records,
    page_size
):
    cursor = configure_cursor(
        mock_db,
        sample_records[:page_size],
        100
    )

    result = mock_db.read_paginated(
        {},
        page=1,
        page_size=page_size
    )

    assert result["page_size"] == page_size
    assert result["total_pages"] == (
        100 + page_size - 1
    ) // page_size

    cursor.limit.assert_called_once_with(page_size)


# Verify pagination metadata across different result sizes.
@pytest.mark.parametrize(
    "total_records, page, page_size, expected_pages,"
    "has_previous, has_next",
    [
        (0, 1, 10, 0, False, False),
        (1, 1, 10, 1, False, False),
        (10, 1, 10, 1, False, False),
        (11, 1, 10, 2, False, True),
        (11, 2, 10, 2, True, False),
        (100, 5, 10, 10, True, True),
        (100, 10, 10, 10, True, False),
        (100, 11, 10, 10, True, False),
        (101, 11, 10, 11, True, False),
        (10000, 1000, 10, 1000, True, False),
    ]
)
def test_pagination_metadata(
    mock_db,
    sample_records,
    total_records,
    page,
    page_size,
    expected_pages,
    has_previous,
    has_next
):
    offset = (page - 1) * page_size

    record_count = max(
        0,
        min(page_size, total_records - offset)
    )

    configure_cursor(
        mock_db,
        sample_records[:record_count],
        total_records
    )

    result = mock_db.read_paginated(
        {},
        page=page,
        page_size=page_size
    )

    assert result["total_records"] == total_records
    assert result["total_pages"] == expected_pages
    assert result["has_previous"] is has_previous
    assert result["has_next"] is has_next
    assert len(result["records"]) == record_count


# Verify filtering is applied to both counting and retrieval.
def test_filtered_paginated_read(
    mock_db,
    sample_records
):
    query = {
        "animal_type": "Dog",
        "breed": {
            "$in": [
                "German Shepherd",
                "Rottweiler"
            ]
        }
    }

    configure_cursor(
        mock_db,
        sample_records,
        25
    )

    result = mock_db.read_paginated(query)

    mock_db.collection.count_documents.assert_called_once_with(
        query
    )

    mock_db.collection.find.assert_called_once_with(
        query
    )

    assert result["total_records"] == 25
    assert result["total_pages"] == 3


# Verify the caller's query remains unchanged.
def test_paginated_read_preserves_query(
    mock_db,
    sample_records
):
    query = {
        "animal_type": "Dog",
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    }

    original_query = deepcopy(query)

    configure_cursor(
        mock_db,
        sample_records,
        50
    )

    mock_db.read_paginated(query)

    assert query == original_query

    database_query = (
        mock_db.collection.find.call_args.args[0]
    )

    assert database_query == query
    assert database_query is not query

    assert (
        database_query["age_upon_outcome_in_weeks"]
        is not query["age_upon_outcome_in_weeks"]
    )


# Verify empty results avoid unnecessary retrieval.
def test_empty_results_skip_find(mock_db):
    mock_db.collection.count_documents.return_value = 0

    result = mock_db.read_paginated({})

    assert result["records"] == []
    assert result["total_pages"] == 0

    mock_db.collection.find.assert_not_called()


# Verify out-of-range pages avoid unnecessary retrieval.
def test_out_of_range_page_skips_find(mock_db):
    mock_db.collection.count_documents.return_value = 20

    result = mock_db.read_paginated({}, page=3)

    assert result["records"] == []
    assert result["total_records"] == 20
    assert result["total_pages"] == 2

    mock_db.collection.find.assert_not_called()


# Verify navigation respects the maximum permitted offset.
def test_maximum_offset_navigation(
    mock_db,
    sample_records
):
    cursor = configure_cursor(
        mock_db,
        sample_records,
        200000
    )

    result = mock_db.read_paginated(
        {},
        page=10001,
        page_size=10
    )

    assert result["total_pages"] == 20000
    assert result["has_previous"] is True
    assert result["has_next"] is False

    cursor.skip.assert_called_once_with(100000)


# Verify the next page is available before the offset limit.
def test_navigation_before_maximum_offset(
    mock_db,
    sample_records
):
    configure_cursor(
        mock_db,
        sample_records,
        200000
    )

    result = mock_db.read_paginated(
        {},
        page=10000,
        page_size=10
    )

    assert result["has_next"] is True


# Reject invalid queries before contacting MongoDB.
@pytest.mark.parametrize(
    "query",
    [
        None,
        [],
        "animal_type",
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$in": []}},
    ]
)
def test_invalid_queries_do_not_access_database(
    mock_db,
    query
):
    with pytest.raises(DatabaseValidationError):
        mock_db.read_paginated(query)

    mock_db.collection.count_documents.assert_not_called()
    mock_db.collection.find.assert_not_called()


# Reject invalid pagination before contacting MongoDB.
@pytest.mark.parametrize(
    "page, page_size",
    [
        (0, 10),
        (True, 10),
        (1, 0),
        (1, 101),
        (10002, 10),
    ]
)
def test_invalid_pagination_does_not_access_database(
    mock_db,
    page,
    page_size
):
    with pytest.raises(DatabaseValidationError):
        mock_db.read_paginated(
            {},
            page=page,
            page_size=page_size
        )

    mock_db.collection.count_documents.assert_not_called()
    mock_db.collection.find.assert_not_called()


# Verify sanitized count operation errors.
def test_count_operation_error(mock_db):
    mock_db.collection.count_documents.side_effect = (
        PyMongoError("Sensitive internal database details")
    )

    with pytest.raises(DatabaseOperationError) as error:
        mock_db.read_paginated({})

    assert str(error.value) == (
        "Unable to retrieve paginated animal records."
    )

    assert error.value.__suppress_context__ is True

    mock_db.collection.find.assert_not_called()


# Verify sanitized find operation errors.
def test_find_operation_error(mock_db):
    mock_db.collection.count_documents.return_value = 10

    mock_db.collection.find.side_effect = (
        PyMongoError("Sensitive internal database details")
    )

    with pytest.raises(DatabaseOperationError) as error:
        mock_db.read_paginated({})

    assert str(error.value) == (
        "Unable to retrieve paginated animal records."
    )

    assert error.value.__suppress_context__ is True


# Verify sanitized cursor operation errors.
@pytest.mark.parametrize(
    "operation",
    ["sort", "skip", "limit", "__iter__"]
)
def test_cursor_operation_errors(
    mock_db,
    sample_records,
    operation
):
    cursor = configure_cursor(
        mock_db,
        sample_records,
        100
    )

    getattr(cursor, operation).side_effect = (
        PyMongoError("Sensitive internal database details")
    )

    with pytest.raises(DatabaseOperationError) as error:
        mock_db.read_paginated({})

    assert str(error.value) == (
        "Unable to retrieve paginated animal records."
    )

    assert error.value.__suppress_context__ is True