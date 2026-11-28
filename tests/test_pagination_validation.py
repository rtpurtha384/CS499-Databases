#Unit tests for database pagination parameter validation
import pytest
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError)

# Verify valid pagination parameters and calculated offsets.
@pytest.mark.parametrize(
    "page, page_size, expected_offset",
    [
        (1, 10, 0),
        (2, 10, 10),
        (3, 25, 50),
        (1, 1, 0),
        (2, 1, 1),
        (1, 100, 0),
        (2, 100, 100),
        (1000, 10, 9990),
        (10001, 10, 100000),
        (100001, 1, 100000),
        (1001, 100, 100000),
        (33334, 3, 99999),
    ]
)
def test_valid_pagination_parameters(
    page,
    page_size,
    expected_offset
):
    assert AnimalShelter._validate_pagination(
        page,
        page_size
    ) == expected_offset


# Reject invalid page numbers.
@pytest.mark.parametrize(
    "page",
    [
        0,
        -1,
        -100,
        1.5,
        "1",
        True,
        False,
        None,
        [],
        {},
        float("nan"),
        float("inf"),
    ]
)
def test_invalid_page_numbers(page):
    with pytest.raises(DatabaseValidationError):
        AnimalShelter._validate_pagination(page, 10)


# Reject invalid page sizes.
@pytest.mark.parametrize(
    "page_size",
    [
        0,
        -1,
        -100,
        101,
        1000,
        10.5,
        "10",
        True,
        False,
        None,
        [],
        {},
        float("nan"),
        float("inf"),
    ]
)
def test_invalid_page_sizes(page_size):
    with pytest.raises(DatabaseValidationError):
        AnimalShelter._validate_pagination(
            1,
            page_size
        )


# Reject offsets exceeding the configured maximum.
@pytest.mark.parametrize(
    "page, page_size",
    [
        (10002, 10),
        (100002, 1),
        (1002, 100),
        (33335, 3),
        (10**100, 10),
    ]
)
def test_excessive_pagination_offsets(page, page_size):
    with pytest.raises(
        DatabaseValidationError,
        match="Pagination offset cannot exceed"
    ):
        AnimalShelter._validate_pagination(
            page,
            page_size
        )


# Verify the centralized pagination configuration.
def test_pagination_configuration():
    assert AnimalShelter.DEFAULT_PAGE == 1
    assert AnimalShelter.DEFAULT_PAGE_SIZE == 10
    assert AnimalShelter.MAX_PAGE_SIZE == 100
    assert AnimalShelter.MAX_PAGE_OFFSET == 100000