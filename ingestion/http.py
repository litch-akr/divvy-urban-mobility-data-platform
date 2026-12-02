import time
from pathlib import Path

import requests


MAX_ATTEMPTS = 4
REQUEST_TIMEOUT = (10, 60)


def download_to_file(
    url: str,
    destination: Path,
    params: dict[str, str] | None = None,
) -> None:
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            with requests.get(
                url,
                params=params,
                timeout=REQUEST_TIMEOUT,
                stream=True,
            ) as response:
                response.raise_for_status()
                with destination.open("wb") as output:
                    for chunk in response.iter_content(chunk_size=64 * 1024):
                        if chunk:
                            output.write(chunk)
            return
        except requests.RequestException:
            destination.unlink(missing_ok=True)
            if attempt == MAX_ATTEMPTS:
                raise
            time.sleep(2 ** (attempt - 1))
