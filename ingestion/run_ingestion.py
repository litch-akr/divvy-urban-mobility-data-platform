import argparse
import calendar
import logging
import re
import zipfile
from collections.abc import Callable

import requests
from minio.error import MinioException

from . import chicago, divvy, weather
from .config import create_minio_client


LOGGER = logging.getLogger("ingestion")
EXPECTED_ERRORS = (
    MinioException,
    OSError,
    requests.RequestException,
    ValueError,
    zipfile.BadZipFile,
)


def _month(value: str) -> str:
    if not re.fullmatch(r"\d{6}", value):
        raise argparse.ArgumentTypeError("months must use YYYYMM format")
    try:
        year, month = int(value[:4]), int(value[4:])
        calendar.monthrange(year, month)
    except (ValueError, OverflowError) as error:
        raise argparse.ArgumentTypeError(f"invalid month: {value}") from error
    return value


def _run_one(label: str, operation: Callable[[], tuple[str, int, str]]) -> bool:
    try:
        status, size, key = operation()
    except EXPECTED_ERRORS as error:
        LOGGER.error("%s failed size=0 bytes: %s", label, error)
        return False
    LOGGER.info("%s %s size=%d bytes key=%s", label, status, size, key)
    return True


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Ingest raw data into MinIO Bronze")
    parser.add_argument("--months", nargs="+", required=True, type=_month)
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    client = create_minio_client()
    succeeded = True

    for month in arguments.months:
        succeeded &= _run_one(
            f"divvy[{month}]",
            lambda selected_month=month: divvy.ingest_month(
                client, selected_month, arguments.force
            ),
        )
        succeeded &= _run_one(
            f"weather[{month}]",
            lambda selected_month=month: weather.ingest_month(
                client, selected_month, arguments.force
            ),
        )

    succeeded &= _run_one(
        "chicago[community_areas]",
        lambda: chicago.ingest_community_areas(client, arguments.force),
    )
    return 0 if succeeded else 1


if __name__ == "__main__":
    raise SystemExit(main())
