# Automated integration tests for the get_breed_distribution method of the AnimalShelter class
from collections import Counter
from copy import deepcopy
import pytest
from CRUD_Python_Module import DatabaseValidationError

pytestmark = pytest.mark.integration

# --------------------------------------------------
# Fixtures and helpers
# --------------------------------------------------

@pytest.fixture
def aggregation_records(
    integration_db,
    animal_factory
):

    specifications = [
        ("001", "Dog", "German Shepherd", 26, "Intact Male"),
        ("002", "Dog", "German Shepherd", 52, "Intact Male"),
        ("003", "Dog", "German Shepherd", 104, "Intact Male"),
        ("004", "Dog", "German Shepherd", 156, "Intact Male"),
        ("005", "Dog", "Labrador Retriever Mix", 26, "Intact Female"),
        ("006", "Dog", "Labrador Retriever Mix", 52, "Intact Female"),
        ("007", "Dog", "Labrador Retriever Mix", 104, "Intact Female"),
        ("008", "Dog", "Rottweiler", 52, "Intact Male"),
        ("009", "Dog", "Rottweiler", 104, "Intact Male"),
        ("010", "Cat", "Domestic Shorthair", 26, "Intact Female"),
        ("011", "Cat", "Domestic Shorthair", 52, "Intact Female"),
        ("012", "Cat", "Domestic Longhair", 104, "Intact Female")
    ]

    records = []

    for identifier, animal_type, breed, age, sex in specifications:

        record = animal_factory(
            animal_id=f"TEST-AGG-{identifier}",
            animal_type=animal_type,
            breed=breed,
            age_upon_outcome_in_weeks=age,
            sex_upon_outcome=sex
        )

        assert integration_db.create(record)

        records.append(record)

    assert integration_db.collection.count_documents({}) == 12

    return records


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


def reference_distribution(records):

    counts = Counter(
        record["breed"]
        for record in records
    )

    return [
        {"breed": breed, "count": count}
        for breed, count in sorted(
            counts.items(),
            key=lambda item: (
                -item[1],
                item[0]
            )
        )
    ]


# --------------------------------------------------
# Aggregation accuracy
# --------------------------------------------------

def test_complete_distribution(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({})

    assert actual == [
        {"breed": "German Shepherd", "count": 4},
        {"breed": "Labrador Retriever Mix", "count": 3},
        {"breed": "Domestic Shorthair", "count": 2},
        {"breed": "Rottweiler", "count": 2},
        {"breed": "Domestic Longhair", "count": 1}
    ]


def test_distribution_matches_python(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({})

    assert actual == reference_distribution(
        aggregation_records
    )


def test_all_records_represented(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({})

    assert sum(
        item["count"]
        for item in actual
    ) == 12


def test_result_structure(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({})

    assert all(
        set(item) == {"breed", "count"}
        and isinstance(item["breed"], str)
        and type(item["count"]) is int
        and item["count"] > 0
        for item in actual
    )


def test_deterministic_order(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({})

    expected = sorted(
        actual,
        key=lambda item: (
            -item["count"],
            item["breed"]
        )
    )

    assert actual == expected


def test_repeatable_results(
    integration_db,
    aggregation_records
):

    first = integration_db.get_breed_distribution({})
    second = integration_db.get_breed_distribution({})

    assert first == second


def test_empty_collection(integration_db):

    assert integration_db.get_breed_distribution({}) == []


def test_no_matching_records(
    integration_db,
    aggregation_records
):

    assert integration_db.get_breed_distribution({
        "animal_id": "TEST-NONEXISTENT"
    }) == []


# --------------------------------------------------
# Filter composition
# --------------------------------------------------

def test_base_query_filter(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution({
        "animal_type": "Dog"
    })

    assert actual == [
        {"breed": "German Shepherd", "count": 4},
        {"breed": "Labrador Retriever Mix", "count": 3},
        {"breed": "Rottweiler", "count": 2}
    ]


def test_additional_only_filter(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution(
        {},
        additional_filter={
            "animal_type": "Cat"
        }
    )

    assert actual == [
        {"breed": "Domestic Shorthair", "count": 2},
        {"breed": "Domestic Longhair", "count": 1}
    ]


def test_combined_filters(
    integration_db,
    aggregation_records
):

    actual = integration_db.get_breed_distribution(
        {"animal_type": "Dog"},
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    )

    expected = reference_distribution([
        record
        for record in aggregation_records
        if record["animal_type"] == "Dog"
        and record["age_upon_outcome_in_weeks"] >= 52
    ])

    assert actual == expected

    assert sum(
        item["count"]
        for item in actual
    ) == 7


def test_water_rescue_distribution(
    integration_db,
    aggregation_records,
    water_query
):

    assert integration_db.get_breed_distribution(
        water_query
    ) == [
        {"breed": "Labrador Retriever Mix", "count": 3}
    ]


def test_water_rescue_additional_age(
    integration_db,
    aggregation_records,
    water_query
):

    assert integration_db.get_breed_distribution(
        water_query,
        additional_filter={
            "age_upon_outcome_in_weeks": {
                "$gte": 52
            }
        }
    ) == [
        {"breed": "Labrador Retriever Mix", "count": 2}
    ]


@pytest.mark.parametrize(
    "additional_filter",
    [
        {"animal_type": "Cat"},
        {"breed": "German Shepherd"},
        {"sex_upon_outcome": "Intact Male"},
        {"age_upon_outcome_in_weeks": {"$gte": 200}}
    ]
)
def test_conflicting_rescue_filters(
    integration_db,
    aggregation_records,
    water_query,
    additional_filter
):

    assert integration_db.get_breed_distribution(
        water_query,
        additional_filter=additional_filter
    ) == []


def test_empty_additional_filter(
    integration_db,
    aggregation_records,
    water_query
):

    assert integration_db.get_breed_distribution(
        water_query,
        additional_filter={}
    ) == integration_db.get_breed_distribution(
        water_query
    )


def test_overlapping_membership_filter(
    integration_db,
    aggregation_records,
    water_query
):

    actual = integration_db.get_breed_distribution(
        water_query,
        additional_filter={
            "breed": {
                "$in": [
                    "Labrador Retriever Mix",
                    "German Shepherd"
                ]
            }
        }
    )

    assert actual == [
        {"breed": "Labrador Retriever Mix", "count": 3}
    ]


# --------------------------------------------------
# Pagination independence
# --------------------------------------------------

@pytest.mark.parametrize(
    "page,page_size",
    [
        (1, 1),
        (1, 5),
        (2, 5),
        (3, 5),
        (4, 5),
        (1, 100)
    ]
)
def test_pagination_independence(
    integration_db,
    aggregation_records,
    page,
    page_size
):

    paginated = integration_db.read_paginated(
        {},
        page=page,
        page_size=page_size
    )

    actual = integration_db.get_breed_distribution({})

    assert len(paginated["records"]) <= page_size

    assert paginated["total_records"] == 12

    assert sum(
        item["count"]
        for item in actual
    ) == 12

    assert actual == reference_distribution(
        aggregation_records
    )


def test_filtered_pagination_agreement(
    integration_db,
    aggregation_records,
    water_query
):

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    page = integration_db.read_paginated(
        water_query,
        page_size=1,
        additional_filter=additional
    )

    distribution = integration_db.get_breed_distribution(
        water_query,
        additional_filter=additional
    )

    assert len(page["records"]) == 1

    assert page["total_records"] == 2

    assert sum(
        item["count"]
        for item in distribution
    ) == page["total_records"]


# --------------------------------------------------
# Repeated identifiers and legacy data
# --------------------------------------------------

def test_repeated_animal_identifiers(
    integration_db,
    animal_factory
):

    for age in [26, 52, 104]:

        record = animal_factory(
            animal_id="TEST-AGG-REPEATED",
            breed="German Shepherd",
            age_upon_outcome_in_weeks=age
        )

        assert integration_db.create(record)

    actual = integration_db.get_breed_distribution({
        "animal_id": "TEST-AGG-REPEATED"
    })

    assert actual == [
        {"breed": "German Shepherd", "count": 3}
    ]


def test_missing_and_null_legacy_breeds(
    integration_db,
    animal_factory
):

    valid = animal_factory(
        animal_id="TEST-AGG-VALID",
        breed="German Shepherd"
    )

    null_breed = animal_factory(
        animal_id="TEST-AGG-NULL"
    )

    null_breed["breed"] = None

    missing_breed = animal_factory(
        animal_id="TEST-AGG-MISSING"
    )

    missing_breed.pop("breed")

    # Direct insertion is intentional for testing
    # legacy data that public write validation rejects.
    # The integration fixture isolates these records.

    integration_db.collection.insert_many([
        valid,
        null_breed,
        missing_breed
    ])

    actual = integration_db.get_breed_distribution({})

    assert actual == [
        {"breed": None, "count": 2},
        {"breed": "German Shepherd", "count": 1}
    ]

    assert sum(
        item["count"]
        for item in actual
    ) == 3


# --------------------------------------------------
# Security and data integrity
# --------------------------------------------------

@pytest.mark.parametrize(
    "invalid_query",
    [
        {"$where": "true"},
        {"$or": []},
        {"$out": "unexpected_collection"},
        {"$merge": "unexpected_collection"},
        {"breed": {"$regex": "Dog"}},
        {"unknown_field": "value"}
    ]
)
def test_invalid_queries_rejected(
    integration_db,
    aggregation_records,
    invalid_query
):

    with pytest.raises(DatabaseValidationError):

        integration_db.get_breed_distribution(
            invalid_query
        )

    with pytest.raises(DatabaseValidationError):

        integration_db.get_breed_distribution(
            {},
            additional_filter=invalid_query
        )


def test_input_preservation(
    integration_db,
    aggregation_records,
    water_query
):

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    original_query = deepcopy(water_query)
    original_additional = deepcopy(additional)

    integration_db.get_breed_distribution(
        water_query,
        additional_filter=additional
    )

    assert water_query == original_query
    assert additional == original_additional


def test_read_only_data_integrity(
    integration_db,
    aggregation_records,
    water_query
):

    before_records = list(
        integration_db.collection.find({}).sort("_id", 1)
    )

    before_indexes = (
        integration_db.collection.index_information()
    )

    before_collections = sorted(
        integration_db.database.list_collection_names()
    )

    integration_db.get_breed_distribution({})

    integration_db.get_breed_distribution(
        water_query
    )

    integration_db.get_breed_distribution(
        water_query,
        additional_filter={
            "animal_type": "Cat"
        }
    )

    after_records = list(
        integration_db.collection.find({}).sort("_id", 1)
    )

    after_indexes = (
        integration_db.collection.index_information()
    )

    after_collections = sorted(
        integration_db.database.list_collection_names()
    )

    assert before_records == after_records
    assert before_indexes == after_indexes
    assert before_collections == after_collections

    assert len(after_records) == 12
