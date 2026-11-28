# Configure indexes for the AnimalShelter database collection.
from pymongo import ASCENDING
from CRUD_Python_Module import AnimalShelter

RESCUE_INDEX_NAME = "idx_rescue_criteria"

RESCUE_INDEX_FIELDS = [
    ("animal_type", ASCENDING),
    ("sex_upon_outcome", ASCENDING),
    ("breed", ASCENDING),
    ("age_upon_outcome_in_weeks", ASCENDING)
]

def main():

    with AnimalShelter() as db:

        if (
            db.database.name != "aac"
            or db.collection.name != "animals"
        ):
            raise RuntimeError(
                "Unexpected database configuration."
            )

        before_count = db.collection.count_documents({})

        print("Existing indexes:")

        for name in db.collection.index_information():
            print(f"  {name}")

        index_name = db.collection.create_index(
            RESCUE_INDEX_FIELDS,
            name=RESCUE_INDEX_NAME
        )

        print(f"\nConfigured index: {index_name}")

        indexes = db.collection.index_information()

        assert RESCUE_INDEX_NAME in indexes

        assert indexes[RESCUE_INDEX_NAME]["key"] == (
            RESCUE_INDEX_FIELDS
        )

        assert db.collection.count_documents({}) == before_count

        print("\nCurrent indexes:")

        for name, details in indexes.items():
            print(f"  {name}: {details['key']}")

        print(f"\nRecords preserved: {before_count:,}")

        print("PASS: Index configuration successful.")


if __name__ == "__main__":
    main()