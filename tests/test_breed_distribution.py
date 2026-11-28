# Automated tests for the get_breed_distribution method of the AnimalShelter class
from copy import deepcopy
from unittest.mock import MagicMock
import pytest
from pymongo.errors import (PyMongoError, OperationFailure, ConnectionFailure)
from CRUD_Python_Module import (AnimalShelter, DatabaseOperationError, DatabaseValidationError)

# --------------------------------------------------
# Fixtures and helpers
# --------------------------------------------------

@pytest.fixture
def db():
    instance = AnimalShelter.__new__(AnimalShelter)
    instance.collection = MagicMock()
    instance.collection.aggregate.return_value = iter([])
    return instance


@pytest.fixture
def sample_distribution():
    return [
        {"breed": "German Shepherd", "count": 6},
        {"breed": "Labrador Retriever Mix", "count": 4},
        {"breed": "Rottweiler", "count": 2}
    ]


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


def submitted_pipeline(db):
    db.collection.aggregate.assert_called_once()
    return db.collection.aggregate.call_args.args[0]


# --------------------------------------------------
# Pipeline construction
# --------------------------------------------------

def test_complete_aggregation_pipeline(db):

    query = {"animal_type": "Dog"}

    db.get_breed_distribution(query)

    assert submitted_pipeline(db) == [
        {
            "$match": query
        },
        {
            "$group": {
                "_id": "$breed",
                "count": {"$sum": 1}
            }
        },
        {
            "$sort": {
                "count": -1,
                "_id": 1
            }
        },
        {
            "$project": {
                "_id": 0,
                "breed": "$_id",
                "count": 1
            }
        }
    ]


def test_no_write_or_pagination_stages(db):

    db.get_breed_distribution({})

    pipeline = submitted_pipeline(db)

    prohibited = {
        "$out",
        "$merge",
        "$skip",
        "$limit"
    }

    assert all(
        prohibited.isdisjoint(stage)
        for stage in pipeline
    )


# --------------------------------------------------
# Filter composition
# --------------------------------------------------

@pytest.mark.parametrize(
    "base,additional,expected",
    [
        pytest.param(
            {},
            None,
            {},
            id="empty-query"
        ),
        pytest.param(
            {"animal_type": "Dog"},
            None,
            {"animal_type": "Dog"},
            id="base-only"
        ),
        pytest.param(
            {},
            {"animal_type": "Dog"},
            {"animal_type": "Dog"},
            id="additional-only"
        ),
        pytest.param(
            {"animal_type": "Dog"},
            {},
            {"animal_type": "Dog"},
            id="empty-additional"
        ),
        pytest.param(
            {"animal_type": "Dog"},
            {"breed": "German Shepherd"},
            {
                "$and": [
                    {"animal_type": "Dog"},
                    {"breed": "German Shepherd"}
                ]
            },
            id="combined-filters"
        ),
        pytest.param(
            {"animal_type": "Dog"},
            {"animal_type": "Cat"},
            {
                "$and": [
                    {"animal_type": "Dog"},
                    {"animal_type": "Cat"}
                ]
            },
            id="conflicting-filters"
        )
    ]
)
def test_filter_composition(
    db,
    base,
    additional,
    expected
):

    db.get_breed_distribution(
        base,
        additional_filter=additional
    )

    assert submitted_pipeline(db)[0] == {
        "$match": expected
    }


def test_rescue_criteria_preserved(db, water_query):

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    db.get_breed_distribution(
        water_query,
        additional_filter=additional
    )

    assert submitted_pipeline(db)[0] == {
        "$match": {
            "$and": [
                water_query,
                additional
            ]
        }
    }


# --------------------------------------------------
# Result handling
# --------------------------------------------------

def test_complete_results(db, sample_distribution):

    db.collection.aggregate.return_value = iter(
        sample_distribution
    )

    result = db.get_breed_distribution({})

    assert isinstance(result, list)
    assert result == sample_distribution


def test_empty_results(db):

    assert db.get_breed_distribution({}) == []


def test_result_order_preserved(
    db,
    sample_distribution
):

    db.collection.aggregate.return_value = iter(
        sample_distribution
    )

    result = db.get_breed_distribution({})

    assert [
        item["breed"]
        for item in result
    ] == [
        "German Shepherd",
        "Labrador Retriever Mix",
        "Rottweiler"
    ]


def test_null_breed_group_preserved(db):

    expected = [
        {"breed": "German Shepherd", "count": 3},
        {"breed": None, "count": 2}
    ]

    db.collection.aggregate.return_value = iter(
        expected
    )

    assert db.get_breed_distribution({}) == expected


def test_no_raw_document_retrieval(
    db,
    sample_distribution
):

    db.collection.aggregate.return_value = iter(
        sample_distribution
    )

    assert (
        db.get_breed_distribution({})
        == sample_distribution
    )

    db.collection.aggregate.assert_called_once()
    db.collection.find.assert_not_called()
    db.collection.count_documents.assert_not_called()


# --------------------------------------------------
# Input validation
# --------------------------------------------------

INVALID_QUERIES = [
    pytest.param([], id="invalid-list"),
    pytest.param("Dog", id="invalid-string"),
    pytest.param(123, id="invalid-integer"),
    pytest.param(True, id="invalid-boolean"),
    pytest.param(
        {"unknown_field": "value"},
        id="unknown-field"
    ),
    pytest.param(
        {"breed.name": "Dog"},
        id="dotted-field"
    ),
    pytest.param(
        {"$and": []},
        id="unsupported-and"
    ),
    pytest.param(
        {"$or": []},
        id="unsupported-or"
    ),
    pytest.param(
        {"$where": "true"},
        id="unsupported-where"
    ),
    pytest.param(
        {"$expr": True},
        id="unsupported-expression"
    ),
    pytest.param(
        {"breed": {"$regex": "Dog"}},
        id="unsupported-regex"
    ),
    pytest.param(
        {"breed": {"$ne": "Dog"}},
        id="unsupported-inequality"
    ),
    pytest.param(
        {"breed": {"$in": []}},
        id="empty-membership"
    ),
    pytest.param(
        {"breed": {"$in": "Dog"}},
        id="invalid-membership"
    ),
    pytest.param(
        {"breed": 123},
        id="invalid-field-type"
    ),
    pytest.param(
        {"breed": {}},
        id="empty-conditions"
    ),
    pytest.param(
        {
            "age_upon_outcome_in_weeks": {
                "$gte": 100,
                "$lte": 50
            }
        },
        id="reversed-range"
    ),
    pytest.param(
        {"breed": {"$gte": "Dog"}},
        id="unsupported-string-range"
    ),
    pytest.param(
        {"age_upon_outcome_in_weeks": True},
        id="numeric-boolean"
    ),
    pytest.param(
        {
            "age_upon_outcome_in_weeks": float("inf")
        },
        id="numeric-infinity"
    ),
    pytest.param(
        {"$group": {"_id": "$breed"}},
        id="unsupported-group"
    ),
    pytest.param(
        {"$out": "unexpected_collection"},
        id="unsupported-output"
    ),
    pytest.param(
        {"$merge": "unexpected_collection"},
        id="unsupported-merge"
    )
]


@pytest.mark.parametrize(
    "invalid_query",
    INVALID_QUERIES
)
def test_invalid_base_query_rejected(
    db,
    invalid_query
):

    original = deepcopy(invalid_query)

    with pytest.raises(DatabaseValidationError):
        db.get_breed_distribution(invalid_query)

    assert invalid_query == original

    db.collection.aggregate.assert_not_called()


@pytest.mark.parametrize(
    "invalid_query",
    INVALID_QUERIES
)
def test_invalid_additional_filter_rejected(
    db,
    invalid_query
):

    original = deepcopy(invalid_query)

    with pytest.raises(DatabaseValidationError):

        db.get_breed_distribution(
            {},
            additional_filter=invalid_query
        )

    assert invalid_query == original

    db.collection.aggregate.assert_not_called()


def test_none_base_query_rejected(db):

    with pytest.raises(DatabaseValidationError):
        db.get_breed_distribution(None)

    db.collection.aggregate.assert_not_called()


def test_none_additional_filter_accepted(db):

    assert db.get_breed_distribution(
        {},
        additional_filter=None
    ) == []

    db.collection.aggregate.assert_called_once()


# --------------------------------------------------
# Public interface restrictions
# --------------------------------------------------

@pytest.mark.parametrize(
    "argument,value",
    [
        ("pipeline", [{"$match": {}}]),
        ("group_by", "animal_type"),
        ("output_collection", "unexpected_collection"),
        ("sort", [("breed", 1)]),
        ("page", 1),
        ("page_size", 10)
    ]
)
def test_unsupported_arguments_rejected(
    db,
    argument,
    value
):

    with pytest.raises(TypeError):

        db.get_breed_distribution(
            {},
            **{argument: value}
        )

    db.collection.aggregate.assert_not_called()


def test_additional_filter_keyword_only(db):

    with pytest.raises(TypeError):

        db.get_breed_distribution(
            {},
            {"animal_type": "Dog"}
        )

    db.collection.aggregate.assert_not_called()


# --------------------------------------------------
# Caller input preservation
# --------------------------------------------------

def test_original_filters_preserved(
    db,
    water_query
):

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    original_base = deepcopy(water_query)
    original_additional = deepcopy(additional)

    db.get_breed_distribution(
        water_query,
        additional_filter=additional
    )

    assert water_query == original_base
    assert additional == original_additional


def test_pipeline_uses_independent_copies(
    db,
    water_query
):

    additional = {
        "age_upon_outcome_in_weeks": {
            "$gte": 52
        }
    }

    original_base = deepcopy(water_query)
    original_additional = deepcopy(additional)

    db.get_breed_distribution(
        water_query,
        additional_filter=additional
    )

    pipeline = submitted_pipeline(db)

    composed = pipeline[0]["$match"]["$and"]

    assert composed[0] is not water_query
    assert composed[1] is not additional

    composed[0]["breed"]["$in"].append(
        "Unexpected Breed"
    )

    composed[1][
        "age_upon_outcome_in_weeks"
    ]["$gte"] = 999

    assert water_query == original_base
    assert additional == original_additional


# --------------------------------------------------
# Database exception handling
# --------------------------------------------------

@pytest.mark.parametrize(
    "error_type",
    [
        PyMongoError,
        OperationFailure,
        ConnectionFailure
    ]
)
def test_database_errors_sanitized(
    db,
    error_type
):

    sensitive_message = (
        "Sensitive database connection details"
    )

    db.collection.aggregate.side_effect = error_type(
        sensitive_message
    )

    with pytest.raises(
        DatabaseOperationError
    ) as exc_info:

        db.get_breed_distribution({})

    assert str(exc_info.value) == (
        "Unable to calculate animal breed distribution."
    )

    assert sensitive_message not in str(exc_info.value)

    assert exc_info.value.__suppress_context__ is True

    db.collection.aggregate.assert_called_once()


def test_cursor_iteration_error_sanitized(db):

    def failing_cursor():

        yield {
            "breed": "German Shepherd",
            "count": 3
        }

        raise OperationFailure(
            "Sensitive cursor iteration details"
        )

    db.collection.aggregate.return_value = (
        failing_cursor()
    )

    with pytest.raises(
        DatabaseOperationError
    ) as exc_info:

        db.get_breed_distribution({})

    assert str(exc_info.value) == (
        "Unable to calculate animal breed distribution."
    )

    assert (
        "Sensitive cursor iteration details"
        not in str(exc_info.value)
    )

    assert exc_info.value.__suppress_context__ is True
