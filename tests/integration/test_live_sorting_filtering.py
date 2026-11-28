# Automated tests for the read_paginated method of the AnimalShelter class, which retrieves documents from a MongoDB collection based on a query with pagination support
from copy import deepcopy
import pytest
from bson import ObjectId
from CRUD_Python_Module import (DatabaseValidationError)

pytestmark = pytest.mark.integration

@pytest.fixture
def sorting_records(integration_db, animal_factory):

    # Deliberately use identifiers that do not follow
    # the order in which records are inserted.
    specifications = [
        (8, "Dog", "German Shepherd", 52, "Intact Male"),
        (3, "Dog", "German Shepherd", 52, "Intact Male"),
        (12, "Dog", "Rottweiler", 104, "Intact Male"),
        (1, "Dog", "German Shepherd", 26, "Intact Male"),
        (10, "Cat", "Domestic Shorthair", 52, "Intact Female"),
        (5, "Dog", "Labrador Retriever Mix", 52, "Intact Female"),
        (2, "Dog", "Labrador Retriever Mix", 26, "Intact Female"),
        (11, "Cat", "Domestic Shorthair", 104, "Intact Female"),
        (6, "Dog", "Labrador Retriever Mix", 156, "Intact Female"),
        (4, "Dog", "German Shepherd", 52, "Intact Male"),
        (9, "Dog", "Rottweiler", 26, "Intact Male"),
        (7, "Dog", "Labrador Retriever Mix", 200, "Intact Female")
    ]

    records = []

    for identifier, animal_type, breed, age, sex in specifications:

        record = animal_factory(
            animal_id=f"TEST-SORT-{identifier:03d}",
            animal_type=animal_type,
            breed=breed,
            age_upon_outcome_in_weeks=age,
            sex_upon_outcome=sex
        )

        record["_id"] = ObjectId(
            f"{identifier:024x}"
        )

        records.append(record)

    # Direct insertion is intentional for fixture setup.
    # The public create() method does not accept caller-
    # supplied MongoDB identifiers.
    integration_db.collection.insert_many(
        deepcopy(records)
    )

    assert integration_db.collection.count_documents({}) == 12

    return records


def record_ids(records):

    return [
        record["animal_id"]
        for record in records
    ]


def object_ids(records):

    return [
        record["_id"]
        for record in records
    ]

@pytest.mark.parametrize("direction", [1, -1])
def test_live_string_sorting(
    integration_db,
    sorting_records,
    direction
):

    result = integration_db.read_paginated(
        {},
        page_size=100,
        sort=[("breed", direction)]
    )

    # Independently establish the expected ordering.
    expected = sorted(
        sorting_records,
        key=lambda record: record["_id"]
    )

    expected = sorted(
        expected,
        key=lambda record: record["breed"],
        reverse=(direction == -1)
    )

    assert object_ids(result["records"]) == (
        object_ids(expected)
    )

    assert result["total_records"] == 12


@pytest.mark.parametrize("direction", [1, -1])
def test_live_numeric_sorting(
    integration_db,
    sorting_records,
    direction
):

    result = integration_db.read_paginated(
        {},
        page_size=100,
        sort=[
            ("age_upon_outcome_in_weeks", direction)
        ]
    )

    expected = sorted(
        sorting_records,
        key=lambda record: record["_id"]
    )

    expected = sorted(
        expected,
        key=lambda record: record[
            "age_upon_outcome_in_weeks"
        ],
        reverse=(direction == -1)
    )

    assert object_ids(result["records"]) == (
        object_ids(expected)
    )


@pytest.mark.parametrize("direction", [1, -1])
def test_live_identifier_sorting(
    integration_db,
    sorting_records,
    direction
):

    result = integration_db.read_paginated(
        {},
        page_size=100,
        sort=[("_id", direction)]
    )

    expected = sorted(
        object_ids(sorting_records),
        reverse=(direction == -1)
    )

    assert object_ids(result["records"]) == expected


def test_live_multiple_field_sorting(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {},
        page_size=100,
        sort=[
            ("animal_type", 1),
            ("breed", 1),
            ("age_upon_outcome_in_weeks", -1)
        ]
    )

    expected = sorted(
        sorting_records,
        key=lambda record: (
            record["animal_type"],
            record["breed"],
            -record["age_upon_outcome_in_weeks"],
            record["_id"]
        )
    )

    assert object_ids(result["records"]) == (
        object_ids(expected)
    )


def test_live_automatic_identifier_tie_breaker(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {
            "breed": "German Shepherd",
            "age_upon_outcome_in_weeks": 52
        },
        sort=[
            ("age_upon_outcome_in_weeks", 1)
        ]
    )

    assert record_ids(result["records"]) == [
        "TEST-SORT-003",
        "TEST-SORT-004",
        "TEST-SORT-008"
    ]


def test_live_explicit_descending_tie_breaker(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {
            "breed": "German Shepherd",
            "age_upon_outcome_in_weeks": 52
        },
        sort=[
            ("age_upon_outcome_in_weeks", 1),
            ("_id", -1)
        ]
    )

    assert record_ids(result["records"]) == [
        "TEST-SORT-008",
        "TEST-SORT-004",
        "TEST-SORT-003"
    ]


def test_live_repeatable_sorted_retrieval(
    integration_db,
    sorting_records
):

    sort = [
        ("breed", 1),
        ("age_upon_outcome_in_weeks", -1)
    ]

    first = integration_db.read_paginated(
        {},
        page=2,
        page_size=5,
        sort=sort
    )

    second = integration_db.read_paginated(
        {},
        page=2,
        page_size=5,
        sort=sort
    )

    assert first == second

def test_live_additional_filter_only(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {},
        additional_filter={
            "animal_type": "Dog"
        }
    )

    assert result["total_records"] == 10

    assert len(result["records"]) == 10

    assert all(
        record["animal_type"] == "Dog"
        for record in result["records"]
    )


def test_live_empty_additional_filter(
    integration_db,
    sorting_records
):

    standard = integration_db.read_paginated({
        "animal_type": "Dog"
    })

    additional = integration_db.read_paginated(
        {"animal_type": "Dog"},
        additional_filter={}
    )

    assert additional == standard


def test_live_compatible_filter_composition(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        additional_filter={
            "breed": "German Shepherd"
        }
    )

    assert result["total_records"] == 4

    assert record_ids(result["records"]) == [
        "TEST-SORT-001",
        "TEST-SORT-003",
        "TEST-SORT-004",
        "TEST-SORT-008"
    ]


def test_live_conflicting_string_filters(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        additional_filter={
            "animal_type": "Cat"
        }
    )

    assert result["records"] == []

    assert result["total_records"] == 0

    assert result["total_pages"] == 0

    assert result["has_next"] is False

    assert result["has_previous"] is False


def test_live_overlapping_numeric_filters(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {
            "age_upon_outcome_in_weeks": {
                "$gte": 26,
                "$lte": 156
            }
        },
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    )

    assert result["total_records"] == 8

    assert all(
        52 <= record["age_upon_outcome_in_weeks"] <= 156
        for record in result["records"]
    )


def test_live_conflicting_numeric_filters(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {
            "age_upon_outcome_in_weeks": {
                "$lte": 26
            }
        },
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    )

    assert result["records"] == []

    assert result["total_records"] == 0


def test_live_membership_filter_intersection(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {
            "breed": {
                "$in": [
                    "German Shepherd",
                    "Rottweiler"
                ]
            }
        },
        additional_filter={
            "breed": {
                "$in": [
                    "Rottweiler",
                    "Labrador Retriever Mix"
                ]
            }
        }
    )

    assert result["total_records"] == 2

    assert record_ids(result["records"]) == [
        "TEST-SORT-009",
        "TEST-SORT-012"
    ]


def test_live_identical_filter_conditions(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        additional_filter={
            "animal_type": "Dog"
        }
    )

    standard = integration_db.read_paginated({
        "animal_type": "Dog"
    })

    assert result == standard


@pytest.fixture
def water_query():

    return {
        "animal_type": "Dog",
        "breed": {
            "$in": [
                "Labrador Retriever Mix",
                "Chesapeake Bay Retriever",
                "Newfoundland"
            ]
        },
        "sex_upon_outcome": "Intact Female",
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    }


def test_live_rescue_filter_preserved(
    integration_db,
    sorting_records,
    water_query
):

    result = integration_db.read_paginated(
        water_query
    )

    assert result["total_records"] == 3

    assert record_ids(result["records"]) == [
        "TEST-SORT-002",
        "TEST-SORT-005",
        "TEST-SORT-006"
    ]


def test_live_additional_rescue_filter(
    integration_db,
    sorting_records,
    water_query
):

    result = integration_db.read_paginated(
        water_query,
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    )

    assert result["total_records"] == 2

    assert record_ids(result["records"]) == [
        "TEST-SORT-005",
        "TEST-SORT-006"
    ]


@pytest.mark.parametrize(
    "additional_filter",
    [
        {"animal_type": "Cat"},
        {"breed": "German Shepherd"},
        {"sex_upon_outcome": "Intact Male"},
        {
            "age_upon_outcome_in_weeks": {
                "$gte": 200
            }
        }
    ]
)
def test_live_rescue_criteria_cannot_be_overwritten(
    integration_db,
    sorting_records,
    water_query,
    additional_filter
):

    result = integration_db.read_paginated(
        water_query,
        additional_filter=additional_filter
    )

    assert result["records"] == []

    assert result["total_records"] == 0

    assert result["total_pages"] == 0

@pytest.mark.parametrize(
    "page_size",
    [1, 2, 3, 5, 10, 100]
)
def test_live_sorted_pagination_complete_coverage(
    integration_db,
    sorting_records,
    page_size
):

    sort = [
        ("age_upon_outcome_in_weeks", 1)
    ]

    first = integration_db.read_paginated(
        {},
        page_size=page_size,
        sort=sort
    )

    collected = []

    for page in range(1, first["total_pages"] + 1):

        result = integration_db.read_paginated(
            {},
            page=page,
            page_size=page_size,
            sort=sort
        )

        assert len(result["records"]) <= page_size

        assert result["total_records"] == 12

        collected.extend(result["records"])

    expected = sorted(
        sorting_records,
        key=lambda record: (
            record["age_upon_outcome_in_weeks"],
            record["_id"]
        )
    )

    assert object_ids(collected) == (
        object_ids(expected)
    )

    assert len(collected) == 12

    assert len(set(object_ids(collected))) == 12


def test_live_tie_breaker_across_page_boundaries(
    integration_db,
    sorting_records
):

    query = {
        "breed": "German Shepherd",
        "age_upon_outcome_in_weeks": 52
    }

    collected = []

    for page in range(1, 4):

        result = integration_db.read_paginated(
            query,
            page=page,
            page_size=1,
            sort=[
                ("age_upon_outcome_in_weeks", 1)
            ]
        )

        assert result["total_records"] == 3

        assert result["total_pages"] == 3

        assert len(result["records"]) == 1

        collected.extend(result["records"])

    assert record_ids(collected) == [
        "TEST-SORT-003",
        "TEST-SORT-004",
        "TEST-SORT-008"
    ]


def test_live_combined_sort_filter_pagination(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        page=2,
        page_size=2,
        sort=[
            ("age_upon_outcome_in_weeks", -1)
        ],
        additional_filter={
            "breed": "German Shepherd"
        }
    )

    assert result["total_records"] == 4

    assert result["total_pages"] == 2

    assert result["has_previous"] is True

    assert result["has_next"] is False

    assert record_ids(result["records"]) == [
        "TEST-SORT-008",
        "TEST-SORT-001"
    ]


def test_live_combined_filter_partial_last_page(
    integration_db,
    sorting_records,
    water_query
):

    result = integration_db.read_paginated(
        water_query,
        page=2,
        page_size=2,
        sort=[
            ("age_upon_outcome_in_weeks", -1)
        ]
    )

    assert result["total_records"] == 3

    assert result["total_pages"] == 2

    assert len(result["records"]) == 1

    assert result["has_previous"] is True

    assert result["has_next"] is False

    assert record_ids(result["records"]) == [
        "TEST-SORT-002"
    ]


def test_live_combined_filter_out_of_range_page(
    integration_db,
    sorting_records
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        page=3,
        page_size=2,
        sort=[("breed", 1)],
        additional_filter={
            "breed": "German Shepherd"
        }
    )

    assert result["total_records"] == 4

    assert result["total_pages"] == 2

    assert result["records"] == []

    assert result["has_next"] is False

@pytest.mark.parametrize(
    "sort",
    [
        [],
        [("unknown_field", 1)],
        [("$where", 1)],
        [("breed", True)],
        [("breed", 0)],
        [("breed", 1), ("breed", -1)],
        [
            ("animal_type", 1),
            ("breed", 1),
            ("name", 1),
            ("color", 1)
        ]
    ]
)
def test_live_invalid_sort_rejected(
    integration_db,
    sorting_records,
    sort
):

    with pytest.raises(DatabaseValidationError):

        integration_db.read_paginated(
            {},
            sort=sort
        )


@pytest.mark.parametrize(
    "additional_filter",
    [
        [],
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"$and": [{"animal_type": "Dog"}]},
        {"$or": [{"animal_type": "Dog"}]},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$regex": "Dog"}},
        {"animal_type": {"$in": []}}
    ]
)
def test_live_invalid_additional_filter_rejected(
    integration_db,
    sorting_records,
    additional_filter
):

    with pytest.raises(DatabaseValidationError):

        integration_db.read_paginated(
            {},
            additional_filter=additional_filter
        )


def test_live_caller_owned_inputs_preserved(
    integration_db,
    sorting_records
):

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

    integration_db.read_paginated(
        base,
        sort=sort,
        additional_filter=additional
    )

    assert base == original_base

    assert additional == original_additional

    assert sort == original_sort


def test_live_sorted_filtered_retrieval_is_read_only(
    integration_db,
    sorting_records
):

    before = list(
        integration_db.collection
        .find({})
        .sort("_id", 1)
    )

    indexes_before = (
        integration_db.collection.index_information()
    )

    integration_db.read_paginated(
        {"animal_type": "Dog"},
        sort=[("breed", 1)],
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    )

    after = list(
        integration_db.collection
        .find({})
        .sort("_id", 1)
    )

    indexes_after = (
        integration_db.collection.index_information()
    )

    assert before == after

    assert len(after) == 12

    assert indexes_before == indexes_after


def test_live_default_retrieval_compatibility(
    integration_db,
    sorting_records
):

    standard = integration_db.read_paginated({})

    explicit = integration_db.read_paginated(
        {},
        sort=[("_id", 1)],
        additional_filter=None
    )

    assert standard == explicit

    assert standard["total_records"] == 12

    assert len(standard["records"]) == 10


def test_live_sorted_filtered_empty_collection(
    integration_db
):

    result = integration_db.read_paginated(
        {"animal_type": "Dog"},
        sort=[("breed", 1)],
        additional_filter={
            "breed": "German Shepherd"
        }
    )

    assert result["records"] == []

    assert result["total_records"] == 0

    assert result["total_pages"] == 0

    assert result["has_next"] is False

    assert result["has_previous"] is False