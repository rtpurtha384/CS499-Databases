# Automated tests for MongoDB query and operator validation
from copy import deepcopy

import pytest

from bson.objectid import ObjectId

from CRUD_Python_Module import (
    AnimalShelter,
    DatabaseValidationError
)


@pytest.mark.parametrize(
    "query,allow_empty",
    [
        ({}, True),

        ({"animal_type": "Dog"}, True),

        ({
            "animal_type": "Dog",
            "breed": "Beagle"
        }, True),

        ({"animal_type": {"$eq": "Dog"}}, True),

        ({
            "breed": {"$in": ["Beagle", "Poodle"]}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$gt": 26}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$gte": 26}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$lt": 156}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$lte": 156}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gte": 26,
                "$lte": 156
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gt": 26,
                "$lt": 156
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gte": 52,
                "$lte": 52
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$lt": 0}
        }, True),

        ({"name": None}, True),

        ({"name": {"$in": ["Max", None]}}, True),

        ({"_id": ObjectId()}, True),

        ({
            "_id": {"$in": [ObjectId(), ObjectId()]}
        }, True),

        ({"animal_id": "A123456"}, False),

        ({
            "animal_id": {
                "$in": [f"A{i}" for i in range(100)]
            }
        }, True),

        ({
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
        }, True)
    ]
)
def test_valid_queries(query, allow_empty):
    """Verify that supported query structures are accepted."""

    AnimalShelter._validate_query(
        query,
        allow_empty=allow_empty
    )


@pytest.mark.parametrize(
    "query,allow_empty",
    [
        (None, True),

        ("Dog", True),

        (["Dog"], True),

        ({}, False),

        ({"invalid_field": "Dog"}, True),

        ({123: "Dog"}, True),

        ({"animal_type.value": "Dog"}, True),

        ({"$where": "return true"}, True),

        ({"$or": [{"animal_type": "Dog"}]}, True),

        ({"animal_type": {"$ne": "Dog"}}, True),

        ({"breed": {"$regex": "Shepherd"}}, True),

        ({"animal_type": {"$invalid": "Dog"}}, True),

        ({"animal_type": {}}, True),

        ({"animal_type": {"$eq": 123}}, True),

        ({
            "animal_type": {
                "$eq": {"$ne": "Dog"}
            }
        }, True),

        ({"breed": {"$in": []}}, True),

        ({"breed": {"$in": "Beagle"}}, True),

        ({"breed": {"$in": ["Beagle", 123]}}, True),

        ({
            "breed": {"$in": [{"$ne": "Beagle"}]}
        }, True),

        ({
            "animal_id": {
                "$in": [f"A{i}" for i in range(101)]
            }
        }, True),

        ({"animal_type": {"$gt": "Dog"}}, True),

        ({
            "age_upon_outcome_in_weeks": {"$gte": "26"}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {"$gte": True}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gte": 156,
                "$lte": 26
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gt": 52,
                "$lt": 52
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gte": 52,
                "$lt": 52
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$gt": 20,
                "$gte": 26
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$lt": 156,
                "$lte": 150
            }
        }, True),

        ({
            "animal_type": {
                "$eq": "Dog",
                "$in": ["Dog"]
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$eq": 52,
                "$gte": 26
            }
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$in": [52, 53],
                "$gte": 26
            }
        }, True),

        ({"_id": "invalid"}, True),

        ({"animal_type": None}, True),

        ({"animal_type": ["Dog", "Cat"]}, True),

        ({"animal_type": {123: "Dog"}}, True),

        ({"breed": {"$in": ("Beagle", "Poodle")}}, True),

        ({
            "location_lat": {"$gte": float("nan")}
        }, True),

        ({
            "age_upon_outcome_in_weeks": {
                "$lte": float("inf")
            }
        }, True)
    ]
)
def test_invalid_queries(query, allow_empty):
    """Verify that malformed or unsupported queries are rejected."""

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._validate_query(
            query,
            allow_empty=allow_empty
        )


def test_query_validation_preserves_input():
    """Verify that validation does not modify the caller's query."""

    query = {
        "animal_type": "Dog",
        "breed": {
            "$in": ["German Shepherd", "Beagle"]
        },
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    }

    original_query = deepcopy(query)

    AnimalShelter._validate_query(query)

    assert query == original_query