"""Check PostgreSQL vector support without modifying the database."""
import os

import psycopg


def main():
    with psycopg.connect(
        dbname=os.getenv("POSTGRES_DB", "reflecta"),
        user=os.getenv("POSTGRES_USER", "reflecta"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        connect_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT default_version, installed_version FROM pg_available_extensions WHERE name = 'vector'")
            result = cursor.fetchone()
            if result is None:
                raise SystemExit("pgvector is not available on this PostgreSQL server.")
            if result[1] is None:
                raise SystemExit(f"pgvector {result[0]} is available but not enabled in this database.")
            cursor.execute("SELECT '[1,0]'::vector <=> '[0,1]'::vector")
            assert cursor.fetchone()[0] == 1.0
            print(f"pgvector {result[1]} is enabled; cosine distance verified.")


if __name__ == "__main__":
    main()
