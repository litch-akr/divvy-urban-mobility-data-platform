
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from minio import Minio


def _required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def main() -> None:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")

    with psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=_required_env("POSTGRES_DB"),
        user=_required_env("POSTGRES_USER"),
        password=_required_env("POSTGRES_PASSWORD"),
        connect_timeout=5,
    ) as connection:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result != (1,):
                raise RuntimeError(f"Unexpected PostgreSQL result: {result!r}")
    print("PostgreSQL: OK (SELECT 1)")

    minio_client = Minio(
        os.getenv("MINIO_ENDPOINT", "localhost:9000"),
        access_key=_required_env("MINIO_ROOT_USER"),
        secret_key=_required_env("MINIO_ROOT_PASSWORD"),
        secure=False,
    )
    bucket_names = sorted(bucket.name for bucket in minio_client.list_buckets())
    if "bronze" not in bucket_names:
        raise RuntimeError("MinIO bucket 'bronze' is missing")
    print(f"MinIO: OK (buckets: {', '.join(bucket_names)})")


if __name__ == "__main__":
    main()
