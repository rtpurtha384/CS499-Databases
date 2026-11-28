# Automated tests for the sort validation functionality of the AnimalShelter class in the CRUD_Python_Module
import pytest
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError)


@pytest.mark.parametrize(
    "sort, expected",
    [
        (
            None,
            [("_id", 1)]
        ),
        (
            [("breed", 1)],
            [("breed", 1), ("_id", 1)]
        ),
        (
            [("breed", -1)],
            [("breed", -1), ("_id", 1)]
        ),
        (
            [("age_upon_outcome_in_weeks", 1)],
            [
                ("age_upon_outcome_in_weeks", 1),
                ("_id", 1)
            ]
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
            [("_id", 1)],
            [("_id", 1)]
        ),
        (
            [("_id", -1)],
            [("_id", -1)]
        ),
        (
            [("breed", 1), ("_id", -1)],
            [("breed", 1), ("_id", -1)]
        ),
        (
            (("breed", 1),),
            [("breed", 1), ("_id", 1)]
        ),
        (
            [["breed", 1]],
            [("breed", 1), ("_id", 1)]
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
def test_valid_sort_instructions(sort, expected):

    assert AnimalShelter._validate_sort(sort) == expected


@pytest.mark.parametrize(
    "sort",
    [
        [],
        (),
        {},
        "breed",
        123,
        True,
        [("unknown_field", 1)],
        [("$where", 1)],
        [("breed.name", 1)],
        [("breed", 0)],
        [("breed", 2)],
        [("breed", -2)],
        [("breed", True)],
        [("breed", False)],
        [("breed", "1")],
        [("breed", 1.0)],
        [("breed", None)],
        [("breed",)],
        [("breed", 1, "extra")],
        ["breed"],
        [(None, 1)],
        [(123, 1)],
        [("breed", 1), ("breed", -1)],
        [("_id", 1), ("_id", -1)],
        [
            ("animal_type", 1),
            ("breed", 1),
            ("name", 1),
            ("color", 1)
        ]
    ]
)
def test_invalid_sort_instructions(sort):

    with pytest.raises(DatabaseValidationError):

        AnimalShelter._validate_sort(sort)


@pytest.mark.parametrize(
    "field",
    sorted(AnimalShelter.ALLOWED_FIELDS)
)
def test_all_supported_fields_are_sortable(field):

    result = AnimalShelter._validate_sort([
        (field, 1)
    ])

    assert result[0] == (field, 1)

    assert result.count(("_id", 1)) == 1


def test_sort_does_not_modify_original_instructions():

    sort = [["breed", 1]]

    result = AnimalShelter._validate_sort(sort)

    assert sort == [["breed", 1]]

    result.append(("name", -1))

    assert sort == [["breed", 1]]


def test_default_sort_returns_independent_lists():

    first = AnimalShelter._validate_sort(None)

    second = AnimalShelter._validate_sort(None)

    first.append(("breed", 1))

    assert second == [("_id", 1)]

    assert AnimalShelter.DEFAULT_SORT == (("_id", 1),)


def test_sort_configuration():

    assert AnimalShelter.MAX_SORT_FIELDS == 3

    assert AnimalShelter.ALLOWED_SORT_DIRECTIONS == {
        1, -1
    }

    assert AnimalShelter.SORTABLE_FIELDS == (
        AnimalShelter.ALLOWED_FIELDS
    )