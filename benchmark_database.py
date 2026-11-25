
"""
CS 499 - Enhancement Three: Databases
Database Performance Benchmark

Measures MongoDB query execution and application-side
retrieval performance using the original dashboard workloads.
"""

import json
from pathlib import Path
from statistics import mean, median
from time import perf_counter

from pymongo import MongoClient


# Database configuration
MONGO_URI = "mongodb://localhost:27017/"
DATABASE_NAME = "aac"
COLLECTION_NAME = "animals"

# Benchmark configuration
BENCHMARK_RUNS = 10
PAGE_SIZE = 10

OUTPUT_PATH = (
    Path(__file__).resolve().parent
    / "baseline_benchmark_results.json"
)


# Original dashboard query workloads
QUERIES = {
    "Unfiltered Dataset": {},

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

    "Mountain/Wilderness Rescue": {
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

    "Disaster Rescue/Tracking": {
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


def get_execution_stages(plan):
    """Extract execution stages from a MongoDB query plan."""

    stages = []

    if isinstance(plan, dict):

        if "stage" in plan:
            stages.append(plan["stage"])

        for value in plan.values():
            if isinstance(value, (dict, list)):
                stages.extend(get_execution_stages(value))

    elif isinstance(plan, list):

        for item in plan:
            stages.extend(get_execution_stages(item))

    return list(dict.fromkeys(stages))


def benchmark_query(collection, query, paginated=False):
    """Measure query execution and retrieval performance."""

    command = {
        "find": collection.name,
        "filter": query
    }

    if paginated:
        command["sort"] = {"_id": 1}
        command["limit"] = PAGE_SIZE

    explain = collection.database.command(
        "explain",
        command,
        verbosity="executionStats"
    )

    stats = explain["executionStats"]

    stages = get_execution_stages(
        stats["executionStages"]
    )

    retrieval_times = []
    records_returned = 0

    # Perform one warm-up query before recording timings
    cursor = collection.find(query)

    if paginated:
        cursor = cursor.sort("_id", 1).limit(PAGE_SIZE)

    list(cursor)

    # Repeat the workload to reduce timing variability
    for _ in range(BENCHMARK_RUNS):

        start = perf_counter()

        cursor = collection.find(query)

        if paginated:
            cursor = cursor.sort("_id", 1).limit(PAGE_SIZE)

        records = list(cursor)

        elapsed = (perf_counter() - start) * 1000

        retrieval_times.append(elapsed)
        records_returned = len(records)

    return {
        "records_returned": records_returned,
        "documents_examined": stats["totalDocsExamined"],
        "index_keys_examined": stats["totalKeysExamined"],
        "server_execution_ms": stats["executionTimeMillis"],
        "execution_stages": stages,
        "average_retrieval_ms": round(
            mean(retrieval_times), 3
        ),
        "median_retrieval_ms": round(
            median(retrieval_times), 3
        ),
        "minimum_retrieval_ms": round(
            min(retrieval_times), 3
        ),
        "maximum_retrieval_ms": round(
            max(retrieval_times), 3
        )
    }


def print_results(name, results):
    """Display benchmark results in the terminal."""

    print(f"\n{name}")
    print("-" * 50)

    print(
        f"Records returned: "
        f"{results['records_returned']:,}"
    )

    print(
        f"Documents examined: "
        f"{results['documents_examined']:,}"
    )

    print(
        f"Index keys examined: "
        f"{results['index_keys_examined']:,}"
    )

    print(
        f"Server execution time: "
        f"{results['server_execution_ms']} ms"
    )

    print(
        f"Execution stages: "
        f"{', '.join(results['execution_stages'])}"
    )

    print(
        f"Average retrieval time: "
        f"{results['average_retrieval_ms']:.3f} ms"
    )

    print(
        f"Median retrieval time: "
        f"{results['median_retrieval_ms']:.3f} ms"
    )


def main():
    """Execute and save the baseline benchmarks."""

    with MongoClient(
        MONGO_URI,
        serverSelectionTimeoutMS=5000
    ) as client:

        client.admin.command("ping")

        collection = client[DATABASE_NAME][COLLECTION_NAME]

        document_count = collection.count_documents({})

        indexes = [
            index["name"]
            for index in collection.list_indexes()
        ]

        print("CS 499 Database Performance Benchmark")
        print("=" * 50)

        print(f"MongoDB version: {client.server_info()['version']}")
        print(f"Database: {DATABASE_NAME}")
        print(f"Collection: {COLLECTION_NAME}")
        print(f"Document count: {document_count:,}")
        print(f"Existing indexes: {indexes}")
        print(f"Benchmark runs: {BENCHMARK_RUNS}")
        print(f"Page size: {PAGE_SIZE}")

        results = {
            "mongodb_version": client.server_info()["version"],
            "database": DATABASE_NAME,
            "collection": COLLECTION_NAME,
            "document_count": document_count,
            "indexes": indexes,
            "benchmark_runs": BENCHMARK_RUNS,
            "page_size": PAGE_SIZE,
            "queries": {}
        }

        for name, query in QUERIES.items():

            full_results = benchmark_query(
                collection,
                query,
                paginated=False
            )

            paginated_results = benchmark_query(
                collection,
                query,
                paginated=True
            )

            results["queries"][name] = {
                "unbounded": full_results,
                "paginated": paginated_results
            }

            print_results(
                f"{name} - Unbounded",
                full_results
            )

            print_results(
                f"{name} - Paginated",
                paginated_results
            )

        with OUTPUT_PATH.open(
            "w",
            encoding="utf-8"
        ) as output_file:

            json.dump(results, output_file, indent=4)

        print("\n" + "=" * 50)
        print(f"Results saved to: {OUTPUT_PATH}")
        print("Benchmark completed successfully.")


if __name__ == "__main__":
    main()
