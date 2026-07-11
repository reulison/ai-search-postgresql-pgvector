import os
from contextlib import contextmanager
from typing import Iterator

from pgvector.psycopg import register_vector
from psycopg import Connection, connect


def get_database_url() -> str:
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL não configurada.")
    return url


@contextmanager
def get_connection() -> Iterator[Connection]:
    conn = connect(get_database_url())
    register_vector(conn)
    try:
        yield conn
    finally:
        conn.close()
