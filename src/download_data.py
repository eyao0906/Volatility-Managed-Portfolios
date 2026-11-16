"""Download and hash immutable source files from configured primary sources."""

import argparse
import hashlib
import json
import logging
import time
import urllib.error
import urllib.request
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlparse

import yaml


ROOT = Path(__file__).resolve().parents[1]
LOG = logging.getLogger(__name__)


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch(url, destination, retries=3, timeout=30):
    destination.parent.mkdir(parents=True, exist_ok=True)
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "ACTSC974-research/1.0"})
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise OSError(f"HTTP status {response.status}")
                payload = response.read()
            if destination.suffix.lower() == ".zip":
                from io import BytesIO
                with zipfile.ZipFile(BytesIO(payload)) as archive:
                    bad_member = archive.testzip()
                    if bad_member:
                        raise zipfile.BadZipFile(f"Corrupt member: {bad_member}")
            temporary = destination.with_suffix(destination.suffix + ".part")
            temporary.write_bytes(payload)
            temporary.replace(destination)
            return
        except (OSError, urllib.error.URLError, zipfile.BadZipFile) as error:
            last_error = error
            LOG.warning("Download attempt %s/%s failed for %s: %s", attempt, retries, url, error)
            if attempt < retries:
                time.sleep(min(2 ** (attempt - 1), 8))
    raise RuntimeError(f"Unable to download {url} after {retries} attempts: {last_error}")


def acquire(offline=False, force=False):
    sources = yaml.safe_load((ROOT / "config" / "sources.yaml").read_text(encoding="utf-8"))["sources"]
    manifest_path = ROOT / "data" / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"files": []}
    by_id = {(row["id"], row["vintage"]): row for row in manifest["files"]}
    failures = []
    for source in sources:
        vintages = [("current", source["current"])] if "current" in source else [(source.get("vintage", "author_published"), source["url"])]
        if "historical" in source:
            vintages.append(("historical_fiz_202412", source["historical"]))
        for vintage, url in vintages:
            suffix = ".zip" if source["format"] == "french_zip" else ".csv"
            folder = "author" if source["id"] == "author_managed" else vintage
            source_filename = unquote(Path(urlparse(url).path).name)
            destination = ROOT / "data" / "raw" / folder / source_filename
            legacy_path = ROOT / "data" / "raw" / folder / f"{source['id']}{suffix}"
            if not destination.exists() and legacy_path.exists():
                legacy_path.replace(destination)
            if destination.exists() and not force:
                LOG.info("Reusing saved raw file %s", destination.relative_to(ROOT))
            elif offline:
                failures.append({"id": source["id"], "vintage": vintage, "url": url, "error": "missing in offline mode"})
                continue
            else:
                try:
                    fetch(url, destination)
                except RuntimeError as error:
                    failures.append({"id": source["id"], "vintage": vintage, "url": url, "error": str(error)})
                    continue
            by_id[(source["id"], vintage)] = {
                "id": source["id"], "organization": source["organization"],
                "dataset": source["dataset"], "source_url": url,
                "downloaded_at_utc": datetime.fromtimestamp(destination.stat().st_mtime, timezone.utc).isoformat(),
                "filename": destination.name, "relative_path": destination.relative_to(ROOT).as_posix(),
                "sha256": sha256_file(destination), "size_bytes": destination.stat().st_size,
                "vintage": vintage, "frequency": source["frequency"],
                "return_units_raw": "percent" if source["format"] == "french_zip" else "percent",
                "format": source["format"], "status": "downloaded_or_reused",
            }
    manifest["files"] = list(by_id.values())
    manifest["updated_at_utc"] = datetime.now(timezone.utc).isoformat()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (ROOT / "data" / "download_failures.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    errors = acquire(offline=args.offline, force=args.force)
    if errors:
        LOG.error("%s sources could not be retrieved; see data/download_failures.json", len(errors))