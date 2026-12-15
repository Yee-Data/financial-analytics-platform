from getpass import getpass
from pathlib import Path

from dotenv import set_key
from sqlalchemy import URL, create_engine, text


BACKEND_DIR = Path(__file__).resolve().parents[1]
ENV_PATH = BACKEND_DIR / ".env"

PROJECT_REF = "pfdgpwsjtevwkuvjqglc"
POOLER_HOST = "aws-1-ap-south-1.pooler.supabase.com"
POOLER_PORT = 5432
DATABASE_NAME = "postgres"


def configure_role(role, environment_variable):

    password = getpass(f"Enter {role} password: ")

    if not password:
        raise ValueError("Password cannot be empty.")

    url = URL.create(
        drivername="postgresql+psycopg",
        username=f"{role}.{PROJECT_REF}",
        password=password,
        host=POOLER_HOST,
        port=POOLER_PORT,
        database=DATABASE_NAME,
        query={"sslmode": "require"},
    )

    engine = create_engine(
        url,
        connect_args={"connect_timeout": 10},
    )

    try:
        with engine.connect() as connection:

            connected_user = connection.execute(
                text("SELECT current_user")
            ).scalar_one()

            if connected_user != role:
                raise RuntimeError(
                    "Unexpected database role."
                )

        set_key(
            str(ENV_PATH),
            environment_variable,
            url.render_as_string(hide_password=False),
        )

        print(f"{role}: CONNECTION SUCCESSFUL")
        print(f"{environment_variable}: CONFIGURED")

    finally:
        engine.dispose()


def main():

    ENV_PATH.touch(exist_ok=True)

    configure_role(
        "rag_writer",
        "RAG_WRITER_DATABASE_URL",
    )

    configure_role(
        "rag_reader",
        "RAG_READER_DATABASE_URL",
    )

    print("\nRAG DATABASE CONFIGURATION COMPLETE")


if __name__ == "__main__":
    main()