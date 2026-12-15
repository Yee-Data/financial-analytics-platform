from sqlalchemy import text

from rag.database import (
    get_writer_engine,
    get_reader_engine,
)


def validate_connection(engine, expected_role):

    print("\n" + "=" * 60)
    print(f"VALIDATING: {expected_role}")
    print("=" * 60)

    with engine.connect() as connection:

        current_user = connection.execute(
            text("SELECT current_user")
        ).scalar_one()

        assert current_user == expected_role

        print(f"Connected user: {current_user}")

        document_count = connection.execute(
            text("SELECT COUNT(*) FROM rag.documents")
        ).scalar_one()

        chunk_count = connection.execute(
            text("SELECT COUNT(*) FROM rag.chunks")
        ).scalar_one()

        filing_count = connection.execute(
            text(
                "SELECT COUNT(*) "
                "FROM analytics.dim_filing"
            )
        ).scalar_one()

        print(f"Documents: {document_count}")
        print(f"Chunks: {chunk_count}")
        print(f"Financial filings: {filing_count}")

        assert filing_count == 25

        distance = connection.execute(
            text("""
                SELECT
                    '[1,0,0]'::extensions.vector
                    OPERATOR(extensions.<=>)
                    '[1,0,0]'::extensions.vector
            """)
        ).scalar_one()

        assert abs(distance) < 1e-9

        print("Vector operations: PASS")

        for table in ("rag.documents", "rag.chunks"):

            permissions = {}

            for operation in (
                "SELECT",
                "INSERT",
                "UPDATE",
                "DELETE",
            ):

                allowed = connection.execute(
                    text("""
                        SELECT has_table_privilege(
                            current_user,
                            :table_name,
                            :operation
                        )
                    """),
                    {
                        "table_name": table,
                        "operation": operation,
                    },
                ).scalar_one()

                permissions[operation] = allowed

            expected = {
                "SELECT": True,
                "INSERT": expected_role == "rag_writer",
                "UPDATE": expected_role == "rag_writer",
                "DELETE": False,
            }

            assert permissions == expected

            print(f"{table}: PERMISSIONS PASS")

        read_only = connection.execute(
            text("SHOW transaction_read_only")
        ).scalar_one()

        print(f"Read-only transaction: {read_only}")

        if expected_role == "rag_reader":
            assert read_only == "on"

        print(f"{expected_role}: ALL CHECKS PASSED")


def main():

    writer = get_writer_engine()
    reader = get_reader_engine()

    try:

        validate_connection(writer, "rag_writer")
        validate_connection(reader, "rag_reader")

        print("\nALL RAG DATABASE CHECKS PASSED")

    finally:

        writer.dispose()
        reader.dispose()


if __name__ == "__main__":
    main()