"""
CS 499 - Enhancement Three: Databases
Animal Shelter Dataset Import

Imports the original CS 340 animal shelter CSV into
a local MongoDB database for development and testing.
"""

import csv
from pathlib import Path

from pymongo import MongoClient
from pymongo.errors import PyMongoError


# Database configuration
MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "aac"
COLLECTION_NAME = "animals"

# Resolve the dataset relative to this script
CSV_PATH = Path(__file__).resolve().parent / "aac_shelter_outcomes.csv"

# Fields that must be stored as numeric values
INTEGER_FIELDS = {
    "1"
}

FLOAT_FIELDS = {
    "location_lat",
    "location_long",
    "age_upon_outcome_in_weeks"
}


def load_records(csv_path):
    """Read the CSV and convert fields to appropriate data types."""

    records = []

    with csv_path.open(
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as csv_file:

        reader = csv.DictReader(csv_file)

        for row in reader:
            record = {}

            for field, value in row.items():

                if value is None or value.strip() == "":
                    record[field] = None

                elif field in INTEGER_FIELDS:
                    record[field] = int(value)

                elif field in FLOAT_FIELDS:
                    record[field] = float(value)

                else:
                    record[field] = value

            records.append(record)

    return records


def import_dataset():
    """Import the dataset without overwriting existing records."""

    if not CSV_PATH.is_file():
        print(f"Dataset not found: {CSV_PATH}")
        return

    try:
        with MongoClient(
            MONGO_URI,
            serverSelectionTimeoutMS=5000
        ) as client:

            # Verify database connectivity
            client.admin.command("ping")
            print("MongoDB connection successful.")

            database = client[DATABASE_NAME]
            collection = database[COLLECTION_NAME]

            # Prevent accidental duplicate imports
            existing_count = collection.count_documents({})

            if existing_count > 0:
                print(
                    f"Collection already contains "
                    f"{existing_count:,} documents."
                )
                print("Import cancelled to prevent duplicate records.")
                return

            records = load_records(CSV_PATH)

            print(f"CSV records loaded: {len(records):,}")

            if not records:
                print("No records available for import.")
                return

            result = collection.insert_many(records)

            print(
                f"Documents inserted: "
                f"{len(result.inserted_ids):,}"
            )

            final_count = collection.count_documents({})

            print(f"Database: {DATABASE_NAME}")
            print(f"Collection: {COLLECTION_NAME}")
            print(f"Final document count: {final_count:,}")

            print("\nExisting indexes:")

            for index in collection.list_indexes():
                print(dict(index))

            print("\nDataset import completed successfully.")

    except (OSError, ValueError, PyMongoError) as error:
        print(f"Dataset import failed: {error}")
        raise SystemExit(1)


if __name__ == "__main__":
    import_dataset()
