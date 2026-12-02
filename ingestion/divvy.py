import csv
import shutil
import zipfile
from datetime import date, timedelta
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory

from minio import Minio

from .http import download_to_file
from .storage import object_exists, object_size, upload


DIVVY_ZIP_URL = "https://divvy-tripdata.s3.amazonaws.com/{month}-divvy-tripdata.zip"


def _validate_misnamed_csv(path: Path, year: int, month_number: int) -> None:
    target_month = (year, month_number)
    previous_month_end = date(year, month_number, 1) - timedelta(days=1)
    target_rows = 0

    with path.open(encoding="utf-8-sig", newline="") as source:
        rows = csv.DictReader(source)
        date_field = next(
            (field for field in ("started_at", "start_time") if field in (rows.fieldnames or [])),
            None,
        )
        if date_field is None:
            raise ValueError("Misnamed Divvy CSV has no supported trip start-time column")

        for row in rows:
            value = row.get(date_field)
            if not value:
                raise ValueError("Misnamed Divvy CSV contains an empty trip start time")
            trip_date = date.fromisoformat(value[:10])
            if (trip_date.year, trip_date.month) == target_month:
                target_rows += 1
            elif trip_date != previous_month_end:
                raise ValueError(
                    f"Misnamed Divvy CSV contains out-of-month date {trip_date.isoformat()}"
                )

    if target_rows == 0:
        raise ValueError("Misnamed Divvy CSV contains no trips for the requested month")


def ingest_month(client: Minio, month: str, force: bool = False) -> tuple[str, int, str]:
    year, month_number = month[:4], month[4:]
    csv_name = f"{month}-divvy-tripdata.csv"
    key = f"divvy/year={year}/month={month_number}/{csv_name}"
    if not force and object_exists(client, key):
        return "skipped", object_size(client, key), key

    with TemporaryDirectory() as temporary_directory:
        archive_path = Path(temporary_directory) / f"{month}.zip"
        csv_path = Path(temporary_directory) / csv_name
        download_to_file(DIVVY_ZIP_URL.format(month=month), archive_path)

        with zipfile.ZipFile(archive_path) as archive:
            csv_members = [
                member
                for member in archive.namelist()
                if PurePosixPath(member).suffix.lower() == ".csv"
                and not PurePosixPath(member).name.startswith("._")
            ]
            matches = [
                member
                for member in csv_members
                if PurePosixPath(member).name == csv_name
            ]
            if len(matches) == 1:
                csv_member = matches[0]
                misnamed = False
            elif not matches and len(csv_members) == 1:
                csv_member = csv_members[0]
                misnamed = True
            else:
                raise ValueError(
                    f"Expected one {csv_name} in Divvy archive, found {len(matches)}; "
                    f"CSV members: {csv_members!r}"
                )
            with archive.open(csv_member) as archived_csv, csv_path.open("wb") as output:
                shutil.copyfileobj(archived_csv, output)

        if misnamed:
            _validate_misnamed_csv(csv_path, int(year), int(month_number))
        size = upload(client, key, csv_path)
    return "downloaded", size, key
