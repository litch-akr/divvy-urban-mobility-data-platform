import calendar
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from minio import Minio

from .http import download_to_file
from .storage import object_exists, object_size, upload


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
HOURLY_VARIABLES = "temperature_2m,precipitation,wind_speed_10m,snowfall"
TIMEZONE = "America/Chicago"
CHICAGO_LATITUDE = 41.8781
CHICAGO_LONGITUDE = -87.6298


def _validate_response(path: Path, year: int, month: int) -> None:
    payload = json.loads(path.read_bytes())
    if payload.get("timezone") != TIMEZONE:
        raise ValueError(f"Open-Meteo response timezone was {payload.get('timezone')!r}")

    expected_rows = calendar.monthrange(year, month)[1] * 24
    hourly = payload.get("hourly")
    times = hourly.get("time") if isinstance(hourly, dict) else None
    if not isinstance(times, list) or len(times) != expected_rows:
        actual_rows = len(times) if isinstance(times, list) else 0
        raise ValueError(
            f"Expected {expected_rows} hourly weather rows, received {actual_rows}"
        )


def ingest_month(client: Minio, month: str, force: bool = False) -> tuple[str, int, str]:
    year, month_number = int(month[:4]), int(month[4:])
    key = (
        f"weather/open-meteo/year={year}/month={month_number:02d}/hourly.json"
    )
    if not force and object_exists(client, key):
        return "skipped", object_size(client, key), key

    last_day = calendar.monthrange(year, month_number)[1]
    params = {
        "latitude": str(CHICAGO_LATITUDE),
        "longitude": str(CHICAGO_LONGITUDE),
        "start_date": f"{year}-{month_number:02d}-01",
        "end_date": f"{year}-{month_number:02d}-{last_day:02d}",
        "hourly": HOURLY_VARIABLES,
        "timezone": TIMEZONE,
    }

    with TemporaryDirectory() as temporary_directory:
        response_path = Path(temporary_directory) / "hourly.json"
        download_to_file(ARCHIVE_URL, response_path, params=params)
        _validate_response(response_path, year, month_number)
        size = upload(client, key, response_path)
    return "downloaded", size, key
