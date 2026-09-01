"""Read-only audit for local X-ray dataset intake artifacts.

The command never extracts archives and never executes notebooks. Raw inputs are
summarized with checksums and structural safety checks; reports contain no image
pixels or CSV row contents.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, Iterable


CHUNK_SIZE = 8 * 1024 * 1024
SUPPORTED_REGISTRY_STATUSES = {
    "approved_for_intake",
    "terms_review_required",
    "manual_credential_required",
    "rejected",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _is_unsafe_zip_name(name: str) -> bool:
    normalized = name.replace("\\", "/")
    pure = PurePosixPath(normalized)
    return (
        pure.is_absolute()
        or bool(re.match(r"^[A-Za-z]:", normalized))
        or ".." in pure.parts
    )


def audit_zip(path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(path) as archive:
        infos = archive.infolist()
        files = [item for item in infos if not item.is_dir()]
        names = [item.filename.replace("\\", "/") for item in files]
        lowered = Counter(name.casefold() for name in names)
        extensions = Counter(
            Path(item.filename).suffix.lower() or "[none]" for item in files
        )
        uncompressed = sum(item.file_size for item in files)
        compressed = sum(item.compress_size for item in files)
        return {
            "entry_count": len(infos),
            "file_count": len(files),
            "uncompressed_bytes": uncompressed,
            "compressed_payload_bytes": compressed,
            "compression_ratio": round(uncompressed / max(compressed, 1), 3),
            "encrypted_entry_count": sum(bool(item.flag_bits & 0x1) for item in files),
            "unsafe_path_entries": [name for name in names if _is_unsafe_zip_name(name)][:50],
            "case_collisions": sorted(name for name, count in lowered.items() if count > 1)[:50],
            "extensions": dict(extensions.most_common(30)),
            "csv_entries": [name for name in names if name.lower().endswith(".csv")][:100],
            "sample_entries": names[:30],
        }


def audit_csv(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
        sample = handle.read(64 * 1024)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.reader(handle, dialect)
        try:
            header = next(reader)
        except StopIteration:
            return {"row_count": 0, "columns": [], "duplicate_columns": []}
        row_count = sum(1 for _ in reader)
    duplicate_columns = sorted(
        name for name, count in Counter(column.casefold() for column in header).items() if count > 1
    )
    return {
        "row_count": row_count,
        "columns": header,
        "duplicate_columns": duplicate_columns,
        "delimiter": dialect.delimiter,
    }


def audit_notebook(path: Path) -> dict[str, Any]:
    notebook = json.loads(path.read_text(encoding="utf-8-sig"))
    cells = notebook.get("cells") or []
    cell_types = Counter(str(cell.get("cell_type", "unknown")) for cell in cells)
    imports: set[str] = set()
    urls: set[str] = set()
    for cell in cells:
        source = cell.get("source") or []
        text = source if isinstance(source, str) else "".join(str(part) for part in source)
        for line in text.splitlines():
            if re.match(r"^\s*(?:from\s+\S+\s+import|import\s+)", line):
                imports.add(line.strip())
        urls.update(re.findall(r"https?://[^\s\)\]\"'<>]+", text))
    metadata = notebook.get("metadata") or {}
    return {
        "nbformat": notebook.get("nbformat"),
        "nbformat_minor": notebook.get("nbformat_minor"),
        "cell_types": dict(cell_types),
        "kernel": (metadata.get("kernelspec") or {}).get("name"),
        "language": (metadata.get("language_info") or {}).get("name"),
        "imports": sorted(imports),
        "urls": sorted(urls),
        "executed": False,
    }


def audit_pdf(path: Path) -> dict[str, Any]:
    result: dict[str, Any] = {"page_count": None, "metadata": {}, "parser": "unavailable"}
    try:
        from pypdf import PdfReader  # type: ignore
    except ImportError:
        return result
    reader = PdfReader(str(path))
    metadata = reader.metadata or {}
    result.update(
        {
            "page_count": len(reader.pages),
            "metadata": {
                str(key).lstrip("/"): str(value)
                for key, value in metadata.items()
                if value is not None
            },
            "parser": "pypdf",
        }
    )
    return result


def audit_file(path: Path) -> dict[str, Any]:
    path = path.resolve()
    stat = path.stat()
    result: dict[str, Any] = {
        "name": path.name,
        "path": str(path),
        "bytes": stat.st_size,
        "modified_at": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
        "sha256": sha256(path),
        "kind": path.suffix.lower().lstrip(".") or "unknown",
    }
    suffix = path.suffix.lower()
    if suffix == ".zip":
        result["archive"] = audit_zip(path)
    elif suffix == ".csv":
        result["table"] = audit_csv(path)
    elif suffix == ".ipynb":
        result["notebook"] = audit_notebook(path)
    elif suffix == ".pdf":
        result["document"] = audit_pdf(path)
    return result


def load_and_validate_registry(path: Path) -> dict[str, Any]:
    registry = json.loads(path.read_text(encoding="utf-8"))
    items = registry.get("sources") or registry.get("datasets") or []
    ids: set[str] = set()
    errors: list[str] = []
    for index, item in enumerate(items):
        item_id = str(item.get("id", "")).strip()
        if not item_id:
            errors.append(f"item {index} has no id")
        elif item_id in ids:
            errors.append(f"duplicate id: {item_id}")
        ids.add(item_id)
        status = item.get("status")
        if status is not None and status not in SUPPORTED_REGISTRY_STATUSES:
            errors.append(f"{item_id}: unsupported status {status!r}")
        for field in ("source_url", "citation_url", "license_url"):
            value = item.get(field)
            if value is not None and not str(value).startswith("https://"):
                errors.append(f"{item_id}: {field} must use https://")
    if errors:
        raise ValueError("registry validation failed: " + "; ".join(errors))
    return registry


def _markdown(report: dict[str, Any]) -> str:
    lines = [
        "# X-ray dataset intake audit",
        "",
        f"Generated: `{report['generated_at']}`",
        "",
        "The audit is read-only: archives were not extracted and notebooks were not executed.",
        "",
        "| Artifact | Size (GiB) | SHA-256 | Structural result |",
        "|---|---:|---|---|",
    ]
    for item in report["artifacts"]:
        if item.get("error"):
            structural = f"ERROR: {item['error']}"
        elif "archive" in item:
            archive = item["archive"]
            structural = (
                f"ZIP {archive['file_count']} files; "
                f"unsafe={len(archive['unsafe_path_entries'])}; "
                f"encrypted={archive['encrypted_entry_count']}"
            )
        elif "table" in item:
            structural = f"CSV {item['table']['row_count']} rows"
        elif "notebook" in item:
            structural = "Notebook metadata only; not executed"
        elif "document" in item:
            structural = f"PDF pages={item['document']['page_count']}"
        else:
            structural = item.get("kind", "file")
        lines.append(
            f"| `{item.get('name', '')}` | {item.get('bytes', 0) / (1024 ** 3):.3f} | "
            f"`{item.get('sha256', '')}` | {structural} |"
        )
    lines.extend(
        [
            "",
            f"Registry: `{report['registry_path']}`",
            f"Registry sources: **{report['registry_source_count']}**",
            "",
        ]
    )
    return "\n".join(lines)


def _expand_inputs(values: Iterable[str]) -> list[Path]:
    paths: list[Path] = []
    for value in values:
        path = Path(value).expanduser()
        if path.is_dir():
            paths.extend(sorted(child for child in path.iterdir() if child.is_file()))
        else:
            paths.append(path)
    return paths


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("inputs", nargs="+", help="Files or non-recursive directories to audit")
    parser.add_argument(
        "--registry",
        type=Path,
        default=Path("datasets/registry/xray_sources.json"),
    )
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()

    registry_path = args.registry.resolve()
    registry = load_and_validate_registry(registry_path)
    artifacts: list[dict[str, Any]] = []
    for path in _expand_inputs(args.inputs):
        try:
            if not path.is_file():
                raise FileNotFoundError(path)
            artifacts.append(audit_file(path))
        except Exception as exc:  # preserve a complete multi-file audit
            artifacts.append({"name": path.name, "path": str(path), "error": str(exc)})

    report = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "registry_path": str(registry_path),
        "registry_source_count": len(registry.get("sources") or registry.get("datasets") or []),
        "artifacts": artifacts,
        "safety": {
            "archives_extracted": False,
            "notebooks_executed": False,
            "csv_rows_included_in_report": False,
        },
    }
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "xray_intake_audit.json"
    markdown_path = output_dir / "xray_intake_audit.md"
    if json_path.exists() or markdown_path.exists():
        raise FileExistsError(f"refusing to overwrite an existing audit in {output_dir}")
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(_markdown(report), encoding="utf-8")
    print(json.dumps({"json": str(json_path), "markdown": str(markdown_path)}, indent=2))


if __name__ == "__main__":
    main()
