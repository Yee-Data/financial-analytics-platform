import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine


BACKEND_DIR = Path(__file__).resolve().parents[1]

load_dotenv(BACKEND_DIR / ".env")


def create_database_engine(variable_name):

    database_url = os.getenv(variable_name)

    if not database_url:
        raise RuntimeError(
            f"Missing environment variable: {variable_name}"
        )

    return create_engine(
        database_url,
        pool_pre_ping=True,
        pool_size=2,
        max_overflow=1,
        pool_recycle=300,
        connect_args={
            "connect_timeout": 10,
        },
    )


@lru_cache(maxsize=1)
def get_writer_engine():

    return create_database_engine(
        "RAG_WRITER_DATABASE_URL"
    )


@lru_cache(maxsize=1)
def get_reader_engine():

    return create_database_engine(
        "RAG_READER_DATABASE_URL"
    )