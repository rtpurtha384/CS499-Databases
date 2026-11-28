# Live MongoDB integration tests for bounded pagination
from copy import deepcopy
import pytest
from CRUD_Python_Module import DatabaseValidationError

pytestmark = pytest.mark.integration

# Create a predictable collection of synthetic animal records.
@pytest.fixture
def pagination_records(integration_db, animal_factory):

    records = []

    for number in range(25):

        record = animal_factory(
            animal_id=f"TEST-PAGE-{number:03d}",
            animal_type="Dog" if number < 17 else "Cat",
            breed=(
                "German Shepherd"
                if number < 17
                else "Domestic Shorthair"
            ),
            age_upon_outcome_in_weeks=number + 26
        )

        assert integration_db.create(record) is True

        records.append(record)

    assert integration_db.collection.count_documents({}) == 25

    return records


# Verify default pagination.
def test_live_default_pagination(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated({})

    assert result["page"] == 1
    assert result["page_size"] == 10
    assert result["total_records"] == 25
    assert result["total_pages"] == 3
    assert len(result["records"]) == 10
    assert result["has_previous"] is False
    assert result["has_next"] is True


# Verify second-page retrieval.
def test_live_second_page(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated(
        {},
        page=2
    )

    assert result["page"] == 2
    assert len(result["records"]) == 10
    assert result["has_previous"] is True
    assert result["has_next"] is True


# Verify partial final-page retrieval.
def test_live_partial_final_page(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated(
        {},
        page=3
    )

    assert len(result["records"]) == 5
    assert result["total_records"] == 25
    assert result["total_pages"] == 3
    assert result["has_previous"] is True
    assert result["has_next"] is False


# Verify pages contain no overlapping documents.
def test_live_pages_do_not_overlap(
    integration_db,
    pagination_records
):
    first = integration_db.read_paginated({}, page=1)
    second = integration_db.read_paginated({}, page=2)
    third = integration_db.read_paginated({}, page=3)

    first_ids = {
        record["_id"] for record in first["records"]
    }

    second_ids = {
        record["_id"] for record in second["records"]
    }

    third_ids = {
        record["_id"] for record in third["records"]
    }

    assert first_ids.isdisjoint(second_ids)
    assert first_ids.isdisjoint(third_ids)
    assert second_ids.isdisjoint(third_ids)


# Verify all pages collectively return every matching document.
def test_live_complete_page_coverage(
    integration_db,
    pagination_records
):
    retrieved_ids = []

    for page in range(1, 4):

        result = integration_db.read_paginated(
            {},
            page=page
        )

        retrieved_ids.extend(
            record["_id"]
            for record in result["records"]
        )

    expected_ids = {
        record["_id"]
        for record in integration_db.read({})
    }

    assert len(retrieved_ids) == 25
    assert len(set(retrieved_ids)) == 25
    assert set(retrieved_ids) == expected_ids


# Verify deterministic ordering across multiple pages.
def test_live_deterministic_ordering(
    integration_db,
    pagination_records
):
    retrieved_ids = []

    for page in range(1, 4):

        result = integration_db.read_paginated(
            {},
            page=page
        )

        retrieved_ids.extend(
            record["_id"]
            for record in result["records"]
        )

    assert retrieved_ids == sorted(retrieved_ids)


# Verify repeated requests return identical results.
def test_live_repeatable_pagination(
    integration_db,
    pagination_records
):
    first = integration_db.read_paginated({}, page=2)
    repeated = integration_db.read_paginated({}, page=2)

    assert first == repeated


# Verify custom page sizes.
@pytest.mark.parametrize(
    "page_size, expected_records, expected_pages",
    [
        (1, 1, 25),
        (5, 5, 5),
        (10, 10, 3),
        (25, 25, 1),
        (50, 25, 1),
        (100, 25, 1),
    ]
)
def test_live_custom_page_sizes(
    integration_db,
    pagination_records,
    page_size,
    expected_records,
    expected_pages
):
    result = integration_db.read_paginated(
        {},
        page_size=page_size
    )

    assert result["page_size"] == page_size
    assert len(result["records"]) == expected_records
    assert result["total_pages"] == expected_pages
    assert result["total_records"] == 25


# Verify filtered first-page retrieval.
def test_live_filtered_first_page(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated({
        "animal_type": "Dog"
    })

    assert result["total_records"] == 17
    assert result["total_pages"] == 2
    assert len(result["records"]) == 10

    assert all(
        record["animal_type"] == "Dog"
        for record in result["records"]
    )


# Verify filtered final-page retrieval.
def test_live_filtered_final_page(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        page=2
    )

    assert result["total_records"] == 17
    assert result["total_pages"] == 2
    assert len(result["records"]) == 7
    assert result["has_next"] is False

    assert all(
        record["animal_type"] == "Dog"
        for record in result["records"]
    )


# Verify pagination with multiple query conditions.
def test_live_multiple_filter_conditions(
    integration_db,
    pagination_records
):
    query = {
        "animal_type": "Dog",
        "breed": {
            "$in": [
                "German Shepherd",
                "Rottweiler"
            ]
        },
        "age_upon_outcome_in_weeks": {
            "$gte": 30,
            "$lte": 40
        }
    }

    result = integration_db.read_paginated(
        query,
        page_size=5
    )

    assert result["total_records"] == 11
    assert result["total_pages"] == 3
    assert len(result["records"]) == 5

    for record in result["records"]:

        assert record["animal_type"] == "Dog"
        assert record["breed"] == "German Shepherd"

        assert (
            30 <= record["age_upon_outcome_in_weeks"] <= 40
        )


# Verify no matching documents.
def test_live_no_matching_records(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated({
        "animal_type": "Bird"
    })

    assert result["records"] == []
    assert result["total_records"] == 0
    assert result["total_pages"] == 0
    assert result["has_previous"] is False
    assert result["has_next"] is False


# Verify pagination against an empty collection.
def test_live_empty_collection(integration_db):

    result = integration_db.read_paginated({})

    assert result["records"] == []
    assert result["total_records"] == 0
    assert result["total_pages"] == 0
    assert result["has_previous"] is False
    assert result["has_next"] is False


# Verify pages beyond available results.
def test_live_out_of_range_page(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated(
        {},
        page=4
    )

    assert result["records"] == []
    assert result["total_records"] == 25
    assert result["total_pages"] == 3
    assert result["has_next"] is False


# Verify the maximum permitted offset remains valid.
def test_live_maximum_offset(
    integration_db,
    pagination_records
):
    result = integration_db.read_paginated(
        {},
        page=10001,
        page_size=10
    )

    assert result["records"] == []
    assert result["total_records"] == 25
    assert result["total_pages"] == 3
    assert result["has_next"] is False


# Verify pagination does not modify caller-owned queries.
def test_live_query_preservation(
    integration_db,
    pagination_records
):
    query = {
        "animal_type": "Dog",
        "age_upon_outcome_in_weeks": {
            "$gte": 30,
            "$lte": 40
        }
    }

    original_query = deepcopy(query)

    integration_db.read_paginated(query)

    assert query == original_query


# Verify invalid pagination requests are rejected.
@pytest.mark.parametrize(
    "page, page_size",
    [
        (0, 10),
        (-1, 10),
        (True, 10),
        (1, 0),
        (1, 101),
        (1, True),
        (10002, 10),
    ]
)
def test_live_invalid_pagination(
    integration_db,
    pagination_records,
    page,
    page_size
):
    with pytest.raises(DatabaseValidationError):

        integration_db.read_paginated(
            {},
            page=page,
            page_size=page_size
        )

    assert integration_db.collection.count_documents({}) == 25


# Verify invalid queries remain rejected.
@pytest.mark.parametrize(
    "query",
    [
        None,
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$in": []}},
    ]
)
def test_live_invalid_pagination_queries(
    integration_db,
    pagination_records,
    query
):
    with pytest.raises(DatabaseValidationError):

        integration_db.read_paginated(query)

    assert integration_db.collection.count_documents({}) == 25


# Verify pagination does not modify stored documents.
def test_live_pagination_is_read_only(
    integration_db,
    pagination_records
):
    before = list(
        integration_db.collection.find({}).sort("_id", 1)
    )

    integration_db.read_paginated({})
    integration_db.read_paginated({}, page=2)

    integration_db.read_paginated({
        "animal_type": "Dog"
    })

    integration_db.read_paginated(
        {},
        page_size=100
    )

    after = list(
        integration_db.collection.find({}).sort("_id", 1)
    )

    assert before == after


# Verify compatibility with the existing read method.
def test_live_read_method_compatibility(
    integration_db,
    pagination_records
):
    query = {"animal_type": "Dog"}

    original_records = integration_db.read(query)

    paginated_records = (
        integration_db.read_paginated(
            query,
            page_size=100
        )["records"]
    )

    assert len(original_records) == 17
    assert len(paginated_records) == 17

    assert {
        record["_id"] for record in original_records
    } == {
        record["_id"] for record in paginated_records
    }