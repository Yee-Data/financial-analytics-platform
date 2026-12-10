from sqlalchemy import text

from database.connection import engine


def main():
    try:
        with engine.connect() as connection:
            result = connection.execute(
                text("""
                    SELECT
                        current_database(),
                        current_user,
                        current_schema()
                """)
            ).one()

            print("Database connection successful")
            print(f"Database: {result[0]}")
            print(f"Connected user: {result[1]}")
            print(f"Current schema: {result[2]}")

            version = connection.execute(
                text("SHOW server_version")
            ).scalar_one()

            print(f"PostgreSQL version: {version}")

            print("Reusable connection module verified")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()