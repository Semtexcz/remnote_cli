"""Services for discovering and downloading RemNote export assets."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


S3_BASE_URL = "https://remnote-user-data.s3.amazonaws.com/"
S3_NETLOC = "remnote-user-data.s3.amazonaws.com"
LOCAL_FILE_PREFIX = "%LOCAL_FILE%"
URL_RE = re.compile(r"https?://[^\s\"'<>]+")
PLACEHOLDER_RE = re.compile(r"%LOCAL_FILE%[A-Za-z0-9._-]+")


@dataclass(frozen=True)
class AssetRef:
    """A discovered RemNote asset reference."""

    url: str
    filename: str
    source: str
    kind: str


def load_json(path: Path) -> Any:
    """Load a JSON document from disk."""

    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def walk_strings(value: Any) -> Any:
    """Yield every string nested inside a JSON-like structure."""

    if isinstance(value, str):
        yield value
        return
    if isinstance(value, dict):
        for item in value.values():
            yield from walk_strings(item)
        return
    if isinstance(value, list):
        for item in value:
            yield from walk_strings(item)


def normalize_url(url: str) -> str:
    """Drop URL fragments so equivalent asset links deduplicate cleanly."""

    parsed = urllib.parse.urlsplit(url)
    return urllib.parse.urlunsplit(
        (parsed.scheme, parsed.netloc, parsed.path, parsed.query, "")
    )


def is_s3_asset_url(url: str) -> bool:
    """Return whether the URL points at the RemNote asset bucket."""

    parsed = urllib.parse.urlsplit(url)
    return parsed.scheme in {"http", "https"} and parsed.netloc == S3_NETLOC


def placeholder_to_url(placeholder: str) -> str:
    """Convert a RemNote local file placeholder into its S3 asset URL."""

    return S3_BASE_URL + placeholder.removeprefix(LOCAL_FILE_PREFIX)


def filename_from_url(url: str) -> str:
    """Extract a filename from an asset URL."""

    path = urllib.parse.urlsplit(url).path
    name = Path(path).name
    if not name:
        raise ValueError(f"URL has no filename: {url}")
    return name


def discover_assets(rem_data: Any, kb_local_data: Any) -> list[AssetRef]:
    """Discover referenced asset files from the exported RemNote JSON files."""

    assets: dict[str, AssetRef] = {}

    for raw_string in walk_strings(rem_data):
        for candidate in URL_RE.findall(raw_string):
            url = normalize_url(candidate)
            if not is_s3_asset_url(url):
                continue
            filename = filename_from_url(url)
            assets.setdefault(
                url,
                AssetRef(url=url, filename=filename, source="rem.json", kind="s3_url"),
            )

        for placeholder in PLACEHOLDER_RE.findall(raw_string):
            url = placeholder_to_url(placeholder)
            filename = filename_from_url(url)
            assets.setdefault(
                url,
                AssetRef(
                    url=url,
                    filename=filename,
                    source="rem.json",
                    kind="local_placeholder",
                ),
            )

    for doc in kb_local_data.get("docs", []):
        if doc.get("key") != "filesWaitingToUploadRoutesDict":
            continue
        value = doc.get("value")
        if not isinstance(value, dict):
            continue
        for placeholder in value.keys():
            if not isinstance(placeholder, str):
                continue
            if not placeholder.startswith(LOCAL_FILE_PREFIX):
                continue
            url = placeholder_to_url(placeholder)
            filename = filename_from_url(url)
            assets.setdefault(
                url,
                AssetRef(
                    url=url,
                    filename=filename,
                    source="knowledgebase_local_stored_data.json",
                    kind="upload_route",
                ),
            )

    return sorted(assets.values(), key=lambda item: item.filename.lower())


def build_dry_run_records(assets: list[AssetRef], output_dir: Path) -> list[dict[str, Any]]:
    """Build manifest records without downloading any files."""

    return [
        {
            "url": asset.url,
            "filename": asset.filename,
            "source": asset.source,
            "kind": asset.kind,
            "path": str(output_dir / asset.filename),
            "status": "dry_run",
        }
        for asset in assets
    ]


def download_one(
    asset: AssetRef, output_dir: Path, force: bool, timeout: float
) -> dict[str, Any]:
    """Download one discovered asset and return its manifest record."""

    target = output_dir / asset.filename
    record: dict[str, Any] = {
        "url": asset.url,
        "filename": asset.filename,
        "source": asset.source,
        "kind": asset.kind,
        "path": str(target),
    }

    if target.exists() and not force:
        record["status"] = "skipped_existing"
        record["size"] = target.stat().st_size
        return record

    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(
        asset.url,
        headers={"User-Agent": "download_remnote_assets.py/1.0"},
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = response.read()
    except urllib.error.HTTPError as exc:
        record["status"] = "error"
        record["error"] = f"HTTP {exc.code}"
        return record
    except urllib.error.URLError as exc:
        record["status"] = "error"
        record["error"] = str(exc.reason)
        return record
    except Exception as exc:  # pragma: no cover
        record["status"] = "error"
        record["error"] = str(exc)
        return record

    target.write_bytes(payload)
    record["status"] = "downloaded"
    record["size"] = len(payload)
    return record


def download_assets(
    assets: list[AssetRef],
    output_dir: Path,
    workers: int,
    force: bool,
    timeout: float,
    progress_callback: Callable[[], None] | None = None,
) -> list[dict[str, Any]]:
    """Download assets concurrently and return manifest records."""

    records: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as executor:
        futures = {
            executor.submit(download_one, asset, output_dir, force, timeout): asset
            for asset in assets
        }
        for future in as_completed(futures):
            records.append(future.result())
            if progress_callback is not None:
                progress_callback()

    records.sort(key=lambda item: item["filename"].lower())
    return records


def write_manifest(output_dir: Path, records: list[dict[str, Any]]) -> Path:
    """Write the download manifest and return its path."""

    manifest_path = output_dir / "manifest.json"
    manifest: dict[str, Any] = {
        "asset_count": len(records),
        "downloaded": sum(1 for item in records if item["status"] == "downloaded"),
        "skipped_existing": sum(
            1 for item in records if item["status"] == "skipped_existing"
        ),
        "errors": sum(1 for item in records if item["status"] == "error"),
        "assets": records,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    return manifest_path
