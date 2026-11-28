# CS 499 - Final Database Enhancement Verification
from collections import Counter
from copy import deepcopy
from CRUD_Python_Module import (AnimalShelter, DatabaseValidationError)

# Preserve the original rescue query criteria.
RESCUE_QUERIES = {
    "Water Rescue": {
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
    },

    "Mountain Rescue": {
        "animal_type": "Dog",
        "breed": {
            "$in": [
                "German Shepherd",
                "Alaskan Malamute",
                "Old English Sheepdog",
                "Siberian Husky",
                "Rottweiler"
            ]
        },
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {
            "$gte": 26,
            "$lte": 156
        }
    },

    "Disaster Rescue": {
        "animal_type": "Dog",
        "breed": {
            "$in": [
                "Doberman Pinscher",
                "German Shepherd",
                "Golden Retriever",
                "Bloodhound",
                "Rottweiler"
            ]
        },
        "sex_upon_outcome": "Intact Male",
        "age_upon_outcome_in_weeks": {
            "$gte": 20,
            "$lte": 300
        }
    }
}


EXPECTED_COUNTS = {
    "Water Rescue": 17,
    "Mountain Rescue": 5,
    "Disaster Rescue": 4
}


EXPECTED_INDEX_FIELDS = [
    ("animal_type", 1),
    ("sex_upon_outcome", 1),
    ("breed", 1),
    ("age_upon_outcome_in_weeks", 1)
]


checks_passed = 0


def check(condition, description):

    global checks_passed

    if not condition:
        raise AssertionError(
            f"FAIL: {description}"
        )

    checks_passed += 1

    print(f"PASS: {description}")


def main():

    print("=" * 65)
    print("CS 499 - FINAL DATABASE ENHANCEMENT VERIFICATION")
    print("=" * 65)

    with AnimalShelter() as db:

        original_queries = deepcopy(RESCUE_QUERIES)

        ################################
        # Database Configuration
        ################################

        print("\nDATABASE CONFIGURATION")

        check(
            db.database.name == "aac"
            and db.collection.name == "animals",
            "Correct database and collection configuration"
        )

        check(
            db.client.admin.command("ping")["ok"] == 1,
            "MongoDB connection successful"
        )

        ################################
        # Original Dataset Preservation
        ################################

        print("\nORIGINAL DATASET PRESERVATION")

        check(
            db.collection.count_documents({}) == 10000,
            "Original 10,000 outcome records preserved"
        )

        check(
            db.collection.count_documents({
                "animal_type": "Dog"
            }) == 5589,
            "Original 5,589 dog records preserved"
        )

        check(
            db.collection.count_documents({
                "animal_id": "A704287"
            }) == 3,
            "Repeated animal identifiers preserved"
        )

        check(
            db.collection.count_documents({
                "age_upon_outcome_in_weeks": {
                    "$lt": 0
                }
            }) == 1,
            "Original negative-age legacy record preserved"
        )

        check(
            db.collection.count_documents({
                "name": None
            }) == 3044,
            "Original null or missing name count preserved"
        )

        check(
            db.collection.count_documents({
                "outcome_subtype": None
            }) == 5401,
            "Original null or missing outcome subtype count preserved"
        )

        check(
            db.collection.count_documents({
                "outcome_type": None
            }) == 2,
            "Original null or missing outcome type count preserved"
        )

        check(
            db.collection.count_documents({
                "animal_id": {
                    "$regex": "^TEST-"
                }
            }) == 0,
            "No synthetic test records in original collection"
        )

        ################################
        # Database Index Verification
        ################################

        print("\nDATABASE INDEX VERIFICATION")

        indexes = db.collection.index_information()

        check(
            "_id_" in indexes,
            "Original MongoDB identifier index preserved"
        )

        check(
            "idx_rescue_criteria" in indexes,
            "Compound rescue criteria index exists"
        )

        check(
            indexes["idx_rescue_criteria"]["key"]
            == EXPECTED_INDEX_FIELDS,
            "Compound index contains expected fields and order"
        )

        ################################
        # Pagination Verification
        ################################

        print("\nDATABASE PAGINATION")

        first_page = db.read_paginated({})

        check(
            first_page["total_records"] == 10000,
            "Pagination reports correct total record count"
        )

        check(
            len(first_page["records"]) == 10,
            "Default pagination retrieves only ten records"
        )

        check(
            first_page["total_pages"] == 1000,
            "Default pagination reports 1,000 pages"
        )

        second_page = db.read_paginated(
            {},
            page=2
        )

        first_ids = {
            record["_id"]
            for record in first_page["records"]
        }

        second_ids = {
            record["_id"]
            for record in second_page["records"]
        }

        check(
            first_ids.isdisjoint(second_ids),
            "Consecutive pages contain distinct records"
        )

        maximum_page = db.read_paginated(
            {},
            page_size=100
        )

        check(
            len(maximum_page["records"]) == 100,
            "Maximum supported page size works"
        )

        last_page = db.read_paginated(
            {},
            page=1000
        )

        check(
            len(last_page["records"]) == 10
            and not last_page["has_next"],
            "Final page and navigation metadata are correct"
        )

        ################################
        # Database Sorting Verification
        ################################

        print("\nDATABASE SORTING")

        ascending = db.read_paginated(
            {},
            sort=[("_id", 1)]
        )

        descending = db.read_paginated(
            {},
            sort=[("_id", -1)]
        )

        check(
            ascending["records"] == first_page["records"],
            "Default identifier sorting is deterministic"
        )

        check(
            descending["records"]
            == list(reversed(last_page["records"])),
            "Descending database sorting works"
        )

        ################################
        # Original Rescue Filter Verification
        ################################

        print("\nORIGINAL RESCUE FILTERS")

        for name, query in RESCUE_QUERIES.items():

            expected = EXPECTED_COUNTS[name]

            result = db.read_paginated(query)

            check(
                result["total_records"] == expected,
                f"{name} returns {expected} matching records"
            )

            distribution = db.get_breed_distribution(query)

            check(
                sum(
                    group["count"]
                    for group in distribution
                ) == expected,
                f"{name} aggregation represents all matching records"
            )

        ################################
        # Additional Database Filters
        ################################

        print("\nADDITIONAL DATABASE FILTERS")

        dogs = db.read_paginated(
            {},
            additional_filter={
                "animal_type": "Dog"
            }
        )

        check(
            dogs["total_records"] == 5589,
            "Additional animal type filtering works"
        )

        water_query = RESCUE_QUERIES["Water Rescue"]

        older_water_dogs = db.read_paginated(
            water_query,
            additional_filter={
                "age_upon_outcome_in_weeks": {
                    "$gte": 52
                }
            }
        )

        check(
            older_water_dogs["total_records"] == 11,
            "Additional age filtering preserves rescue criteria"
        )

        conflicting = db.read_paginated(
            water_query,
            additional_filter={
                "animal_type": "Cat"
            }
        )

        check(
            conflicting["total_records"] == 0
            and conflicting["records"] == [],
            "Conflicting filters safely return no records"
        )

        ################################
        # Database Aggregation
        ################################

        print("\nDATABASE AGGREGATION")

        distribution = db.get_breed_distribution({})

        check(
            len(distribution) == 817,
            "Original 817 breed groups preserved"
        )

        check(
            sum(
                group["count"]
                for group in distribution
            ) == 10000,
            "Aggregation represents all 10,000 outcome records"
        )

        check(
            distribution[0] == {
                "breed": "Domestic Shorthair Mix",
                "count": 3009
            },
            "Largest breed group is correct"
        )

        # Retrieve all records only for independent verification.
        # The enhanced dashboard does not perform this operation.
        reference_counts = Counter(
            record["breed"]
            for record in db.read({})
        )

        expected_distribution = [
            {
                "breed": breed,
                "count": count
            }
            for breed, count in sorted(
                reference_counts.items(),
                key=lambda item: (
                    -item[1],
                    item[0]
                )
            )
        ]

        check(
            distribution == expected_distribution,
            "MongoDB aggregation matches independent Python calculation"
        )

        check(
            db.get_breed_distribution({
                "animal_id": "TEST-NONEXISTENT"
            }) == [],
            "Empty aggregation results handled correctly"
        )

        check(
            db.get_breed_distribution(
                water_query,
                additional_filter={
                    "animal_type": "Cat"
                }
            ) == [],
            "Aggregation preserves conflicting filter conditions"
        )

        ################################
        # Database Security Verification
        ################################

        print("\nDATABASE SECURITY")

        try:

            db.read_paginated(
                {"$where": "true"}
            )

        except DatabaseValidationError:

            check(
                True,
                "Unsupported query operator rejected"
            )

        else:

            check(
                False,
                "Unsupported query operator rejected"
            )

        try:

            db.read_paginated(
                {},
                page_size=101
            )

        except DatabaseValidationError:

            check(
                True,
                "Excessive page size rejected"
            )

        else:

            check(
                False,
                "Excessive page size rejected"
            )

        try:

            db.get_breed_distribution({
                "$out": "unexpected_collection"
            })

        except DatabaseValidationError:

            check(
                True,
                "Unauthorized aggregation stage rejected"
            )

        else:

            check(
                False,
                "Unauthorized aggregation stage rejected"
            )

        ################################
        # Final Data Integrity and Cleanup
        ################################

        print("\nFINAL DATA INTEGRITY AND CLEANUP")

        check(
            RESCUE_QUERIES == original_queries,
            "Original rescue query definitions remain unchanged"
        )

        check(
            db.collection.count_documents({}) == 10000,
            "Original record count unchanged after verification"
        )

        check(
            db.collection.index_information() == indexes,
            "Index definitions unchanged after verification"
        )

        check(
            db.client[
                "aac_cs499_test"
            ].list_collection_names() == [],
            "Temporary integration test collections cleaned up"
        )

    check(
        db.client is None,
        "Database connection properly closed"
    )

    print("\n" + "=" * 65)
    print(f"FINAL RESULT: {checks_passed} verification checks passed.")
    print("=" * 65)


if __name__ == "__main__":
    main()
