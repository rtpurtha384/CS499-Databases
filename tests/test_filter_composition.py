# Automated tests for the _compose_query method of the AnimalShelter class in the CRUD_Python_Module
from copy import deepcopy
import pytest
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError)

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
            {"animal_type": "Dog"},
            {"animal_type": "Dog"},
            {
                "$and": [
                    {"animal_type": "Dog"},
                    {"animal_type": "Dog"}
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
        ),
        (
            {
                "breed": {
                    "$in": [
                        "German Shepherd",
                        "Rottweiler"
                    ]
                }
            },
            {"breed": "German Shepherd"},
            {
                "$and": [
                    {
                        "breed": {
                            "$in": [
                                "German Shepherd",
                                "Rottweiler"
                            ]
                        }
                    },
                    {"breed": "German Shepherd"}
                ]
            }
        )
    ]
)
def test_valid_filter_composition(
    base,
    additional,
    expected
):

    result = AnimalShelter._compose_query(
        base,
        additional
    )

    assert result == expected


@pytest.mark.parametrize(
    "invalid_query",
    [
        [],
        "animal_type",
        123,
        True,
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"$and": [{"animal_type": "Dog"}]},
        {"$or": [{"animal_type": "Dog"}]},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$regex": "Dog"}},
        {"animal_type": {"$in": []}},
        {"animal_type": {"$in": [123]}},
        {"animal_type": 123},
        {"animal_type": {}},
        {
            "age_upon_outcome_in_weeks": {
                "$gte": 100,
                "$lte": 50
            }
        },
        {"breed": {"$gt": "German Shepherd"}}
    ]
)
def test_invalid_base_query_rejected(invalid_query):

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._compose_query(
            invalid_query,
            {}
        )


@pytest.mark.parametrize(
    "invalid_filter",
    [
        [],
        "animal_type",
        123,
        True,
        {"unknown_field": "value"},
        {"$where": "invalid"},
        {"$and": [{"animal_type": "Dog"}]},
        {"$or": [{"animal_type": "Dog"}]},
        {"animal_type": {"$ne": "Dog"}},
        {"animal_type": {"$regex": "Dog"}},
        {"animal_type": {"$in": []}},
        {"animal_type": {"$in": [123]}},
        {"animal_type": 123},
        {"animal_type": {}},
        {
            "age_upon_outcome_in_weeks": {
                "$gte": 100,
                "$lte": 50
            }
        },
        {"breed": {"$gt": "German Shepherd"}}
    ]
)
def test_invalid_additional_filter_rejected(
    invalid_filter
):

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._compose_query(
            {},
            invalid_filter
        )


def test_none_base_query_rejected():

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._compose_query(None)


def test_combined_queries_preserve_original_inputs():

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

    original_base = deepcopy(base)

    original_additional = deepcopy(additional)

    result = AnimalShelter._compose_query(
        base,
        additional
    )

    result["$and"][0]["breed"]["$in"].append(
        "Labrador Retriever Mix"
    )

    result["$and"][1][
        "age_upon_outcome_in_weeks"
    ]["$gte"] = 100

    assert base == original_base

    assert additional == original_additional


def test_base_only_query_is_independently_copied():

    base = {
        "breed": {
            "$in": ["German Shepherd"]
        }
    }

    result = AnimalShelter._compose_query(base)

    result["breed"]["$in"].append("Rottweiler")

    assert base == {
        "breed": {
            "$in": ["German Shepherd"]
        }
    }


def test_additional_only_query_is_independently_copied():

    additional = {
        "breed": {
            "$in": ["German Shepherd"]
        }
    }

    result = AnimalShelter._compose_query(
        {},
        additional
    )

    result["breed"]["$in"].append("Rottweiler")

    assert additional == {
        "breed": {
            "$in": ["German Shepherd"]
        }
    }


def test_empty_query_returns_independent_dictionary():

    base = {}

    result = AnimalShelter._compose_query(base)

    result["animal_type"] = "Dog"

    assert base == {}