"""Download the official FracAtlas Figshare article with checksums and provenance."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path


ARTICLE_ID = 22363012
API_URL = f"https://api.figshare.com/v2/articles/{ARTICLE_ID}"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_json(url: str) -> dict:
    request = urllib.request.Request(url, headers={"User-Agent": "MedAI-dataset-intake/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def download(url: str, target: Path, expected_size: int) -> None:
    partial = target.with_suffix(target.suffix + ".part")
    request = urllib.request.Request(url, headers={"User-Agent": "MedAI-dataset-intake/1.0"})
    with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as output:
        shutil.copyfileobj(response, output, length=1024 * 1024)
    if partial.stat().st_size != expected_size:
        raise RuntimeError(
            f"size mismatch for {target.name}: {partial.stat().st_size} != {expected_size}"
        )
    partial.replace(target)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--destination", default="datasets/raw/fracatlas-v7")
    parser.add_argument("--metadata-only", action="store_true")
    args = parser.parse_args()

    destination = Path(args.destination).resolve()
    destination.mkdir(parents=True, exist_ok=True)
    article = fetch_json(API_URL)
    if int(article.get("id", 0)) != ARTICLE_ID:
        raise RuntimeError("unexpected Figshare article")
    if int(article.get("version", 0)) != 7:
        raise RuntimeError(f"expected FracAtlas v7, received v{article.get('version')}")
    license_name = str((article.get("license") or {}).get("name", ""))
    if "CC BY 4.0" not in license_name.upper().replace("-", " "):
        raise RuntimeError(f"unexpected license: {license_name!r}")

    manifest = {
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "article_api": API_URL,
        "article_id": ARTICLE_ID,
        "version": article.get("version"),
        "doi": article.get("doi"),
        "title": article.get("title"),
        "license": article.get("license"),
        "files": [],
    }
    for item in article.get("files", []):
        record = {
            "id": item.get("id"),
            "name": item.get("name"),
            "size": item.get("size"),
            "download_url": item.get("download_url"),
            "provider_supplied_md5": item.get("supplied_md5"),
        }
        if not args.metadata_only:
            target = destination / Path(str(item["name"])).name
            if not target.exists() or target.stat().st_size != int(item["size"]):
                download(str(item["download_url"]), target, int(item["size"]))
            record["sha256"] = sha256(target)
        manifest["files"].append(record)

    (destination / "intake_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
