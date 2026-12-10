
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from database.connection import engine
from database.models import DimCompany


def get_company_name():
    with engine.connect() as connection:
        return connection.execute(
            select(DimCompany.company_name)
            .where(DimCompany.ticker == "AAPL")
        ).scalar_one()


def main():
    original_name = get_company_name()

    print("TRANSACTION ROLLBACK TEST")
    print(f"Original company name: {original_name}")

    try:
        with engine.begin() as connection:

            connection.execute(
                update(DimCompany)
                .where(DimCompany.ticker == "AAPL")
                .values(company_name="ROLLBACK_TEST")
            )

            print("Temporary update executed")

            # Deliberately violate the NOT NULL constraint
            connection.execute(
                update(DimCompany)
                .where(DimCompany.ticker == "AAPL")
                .values(company_name=None)
            )

            raise RuntimeError(
                "Expected constraint violation did not occur"
            )

    except IntegrityError:
        print("Expected integrity error detected")
        print("Transaction rolled back")

    restored_name = get_company_name()

    print(f"Restored company name: {restored_name}")

    if restored_name != original_name:
        raise RuntimeError("Rollback verification failed")

    print("Rollback verification: PASSED")


if __name__ == "__main__":
    try:
        main()
    finally:
        engine.dispose()
