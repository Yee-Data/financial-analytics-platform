
from time import perf_counter

from loading.reader import prepare_staging_data
from loading.loader import load_warehouse
from database.connection import engine


def main():
    start_time = perf_counter()

    print("=" * 60)
    print("FINANCIAL ANALYTICS WAREHOUSE LOADER")
    print("=" * 60)

    try:
        print("\n[1/3] Reading and validating staging data...")

        financial, evidence, manifest = prepare_staging_data()

        print(f"Financial records: {len(financial)}")
        print(f"Evidence records: {len(evidence)}")
        print(f"Manifest records: {len(manifest)}")
        print("Pre-load validation: PASSED")

        print("\n[2/3] Loading PostgreSQL warehouse...")

        counts = load_warehouse(
            financial,
            evidence,
            manifest,
        )

        print("Database transaction: COMMITTED")

        print("\n[3/3] Warehouse population summary")

        for table_name, count in counts.items():
            print(f"{table_name:35} {count:>5}")

        print("-" * 60)
        print(f"Total warehouse records: {sum(counts.values())}")
        print(f"Execution time: {perf_counter() - start_time:.2f} seconds")
        print("Warehouse load: SUCCESS")

    except Exception as error:
        print("\nWarehouse load: FAILED")
        print(f"Error type: {type(error).__name__}")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
