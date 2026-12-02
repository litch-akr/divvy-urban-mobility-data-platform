import json
from pathlib import Path
from tempfile import TemporaryDirectory

from minio import Minio

from .http import download_to_file
from .storage import object_exists, object_size, upload


COMMUNITY_AREAS_URL = "https://data.cityofchicago.org/resource/igwz-8jzy.json"
EXPECTED_AREA_COUNT = 77


def ingest_community_areas(client: Minio, force: bool = False) -> tuple[str, int, str]:
    key = "chicago/community_areas/community_areas.json"
    if not force and object_exists(client, key):
        return "skipped", object_size(client, key), key

    with TemporaryDirectory() as temporary_directory:
        response_path = Path(temporary_directory) / "community_areas.json"
        download_to_file(COMMUNITY_AREAS_URL, response_path, params={"$limit": "1000"})
        payload = json.loads(response_path.read_bytes())
        if not isinstance(payload, list) or len(payload) != EXPECTED_AREA_COUNT:
            actual_count = len(payload) if isinstance(payload, list) else 0
            raise ValueError(
                f"Expected {EXPECTED_AREA_COUNT} Chicago community areas, "
                f"received {actual_count}"
            )
        size = upload(client, key, response_path)
    return "downloaded", size, key
