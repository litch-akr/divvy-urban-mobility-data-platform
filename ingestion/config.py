import os
from pathlib import Path

from dotenv import load_dotenv
from minio import Minio


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BRONZE_BUCKET = "bronze"

load_dotenv(PROJECT_ROOT / ".env")


def required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def create_minio_client() -> Minio:
    return Minio(
        required_env("MINIO_ENDPOINT"),
        access_key=required_env("MINIO_ROOT_USER"),
        secret_key=required_env("MINIO_ROOT_PASSWORD"),
        secure=False,
    )
