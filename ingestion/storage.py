from pathlib import Path

from minio import Minio
from minio.error import S3Error

from .config import BRONZE_BUCKET


def object_exists(client: Minio, key: str) -> bool:
    try:
        client.stat_object(BRONZE_BUCKET, key)
    except S3Error as error:
        if error.code in {"NoSuchKey", "NotFound"}:
            return False
        raise
    return True


def object_size(client: Minio, key: str) -> int:
    return client.stat_object(BRONZE_BUCKET, key).size


def upload(client: Minio, key: str, source: Path) -> int:
    size = source.stat().st_size
    client.fput_object(BRONZE_BUCKET, key, str(source))
    return size
