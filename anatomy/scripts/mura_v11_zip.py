"""Dependency-light audit and indexing helpers for the official MURA v1.1 ZIP."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import struct
import zipfile
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath


EXPECTED_SHA256 = "d95a96e1e8a4d035ae8f326d1e7498ff69fefa15c1bb072521cf596d542f2588"
ARCHIVE_ROOT = "MURA-v1.1"
REGIONS = ("ELBOW", "FINGER", "FOREARM", "HAND", "HUMERUS", "SHOULDER", "WRIST")
CSV_PATHS = {
    "train_images": f"{ARCHIVE_ROOT}/train_image_paths.csv",
    "train_studies": f"{ARCHIVE_ROOT}/train_labeled_studies.csv",
    "valid_images": f"{ARCHIVE_ROOT}/valid_image_paths.csv",
    "valid_studies": f"{ARCHIVE_ROOT}/valid_labeled_studies.csv",
}
PATIENT_PATTERN = re.compile(r"^patient(?P<identifier>\d+)$", re.IGNORECASE)


@dataclass(frozen=True)
class MuraRecord:
    split: str
    image_path: str
    study_path: str
    patient_id: str
    region: str
    label: int


def normalize_member(value: str, *, directory: bool = False) -> str:
    normalized = value.strip().replace("\\", "/").lstrip("./")
    normalized = normalized.rstrip("/")
    if directory and normalized:
        normalized += "/"
    return normalized


def unsafe_member_reason(name: str) -> str | None:
    raw = name.replace("\\", "/")
    path = PurePosixPath(raw)
    if raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        return "absolute_path"
    if ".." in path.parts:
        return "parent_traversal"
    return None


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verified_appledouble_sidecar(
    archive: zipfile.ZipFile, member: str, referenced_images: set[str]
) -> bool:
    """Recognize bounded AppleDouble metadata, never ignore a file by name alone.

    RFC 1740 appendices A/B describe the big-endian header and entry table.
    Only sidecars of CSV-referenced images are eligible. Unknown, malformed,
    oversized or orphan files remain audit errors; the ZIP is never modified.
    """
    path = PurePosixPath(member)
    if not path.name.startswith("._"):
        return False
    counterpart = str(path.with_name(path.name[2:]))
    if counterpart not in referenced_images:
        return False
    info = archive.getinfo(member)
    if not 26 <= info.file_size <= 1024 * 1024:
        return False
    payload = archive.read(member)  # bounded above; also checks this member's CRC
    magic, version, _filler, count = struct.unpack(">II16sH", payload[:26])
    if magic != 0x00051607 or version != 0x00020000 or count == 0:
        return False
    table_end = 26 + 12 * count
    if table_end > len(payload):
        return False
    identifiers: set[int] = set()
    ranges: list[tuple[int, int]] = []
    for index in range(count):
        entry_id, offset, length = struct.unpack_from(">III", payload, 26 + 12 * index)
        # AppleDouble excludes the data fork (ID 1). Do not hide embedded images.
        if entry_id in {0, 1} or entry_id in identifiers:
            return False
        identifiers.add(entry_id)
        if offset < table_end or offset + length > len(payload):
            return False
        if length:
            ranges.append((offset, offset + length))
    ranges.sort()
    if any(left[1] > right[0] for left, right in zip(ranges, ranges[1:])):
        return False
    return True


def csv_rows(archive: zipfile.ZipFile, member: str) -> list[list[str]]:
    try:
        payload = archive.read(member)
    except KeyError as error:
        raise ValueError(f"required MURA metadata is missing: {member}") from error
    text = io.StringIO(payload.decode("utf-8-sig", errors="strict"), newline="")
    return [row for row in csv.reader(text) if row and any(cell.strip() for cell in row)]


def image_paths(archive: zipfile.ZipFile, member: str) -> list[str]:
    values: list[str] = []
    for row_number, row in enumerate(csv_rows(archive, member), 1):
        if len(row) != 1:
            raise ValueError(f"{member}:{row_number}: expected one image-path column")
        value = normalize_member(row[0])
        if row_number == 1 and value.lower() in {"path", "image_path"}:
            continue
        values.append(value)
    return values


def study_labels(archive: zipfile.ZipFile, member: str) -> dict[str, int]:
    labels: dict[str, int] = {}
    for row_number, row in enumerate(csv_rows(archive, member), 1):
        if len(row) != 2:
            raise ValueError(f"{member}:{row_number}: expected study path and label")
        study = normalize_member(row[0], directory=True)
        if row_number == 1 and study.rstrip("/").lower() in {"path", "study_path"}:
            continue
        try:
            label = int(row[1].strip())
        except ValueError as error:
            raise ValueError(f"{member}:{row_number}: label must be 0 or 1") from error
        if label not in {0, 1}:
            raise ValueError(f"{member}:{row_number}: label must be 0 or 1")
        if study in labels:
            raise ValueError(f"{member}:{row_number}: duplicate study path {study}")
        labels[study] = label
    return labels


def parse_image_record(path: str, split: str, labels: dict[str, int]) -> MuraRecord:
    parts = PurePosixPath(path).parts
    if len(parts) < 6 or parts[0] != ARCHIVE_ROOT or parts[1] != split:
        raise ValueError(f"unexpected MURA image path: {path}")
    region_component = parts[2].upper()
    if not region_component.startswith("XR_") or region_component[3:] not in REGIONS:
        raise ValueError(f"unknown MURA anatomy region: {path}")
    region = region_component[3:]
    patient_match = PATIENT_PATTERN.match(parts[3])
    if not patient_match:
        raise ValueError(f"invalid MURA patient component: {path}")
    study_path = normalize_member(str(PurePosixPath(path).parent), directory=True)
    if study_path not in labels:
        raise ValueError(f"image is not covered by labeled-study CSV: {path}")
    label = labels[study_path]
    suffix = PurePosixPath(study_path.rstrip("/")).name.lower()
    expected_suffix = "_positive" if label == 1 else "_negative"
    if not suffix.endswith(expected_suffix):
        raise ValueError(
            f"study label/path mismatch: {study_path} has label {label}"
        )
    return MuraRecord(
        split=split,
        image_path=path,
        study_path=study_path,
        patient_id=f"patient{patient_match.group('identifier')}",
        region=region,
        label=label,
    )


def audit_archive(
    archive_path: Path,
    *,
    expected_sha256: str = EXPECTED_SHA256,
    compute_sha256: bool = True,
) -> tuple[dict[str, object], list[MuraRecord]]:
    archive_path = Path(archive_path).resolve()
    if not archive_path.is_file():
        raise FileNotFoundError(
            f"MURA archive is not readable: {archive_path}. Restore MURA.zip and rerun."
        )
    digest = file_sha256(archive_path) if compute_sha256 else None
    if expected_sha256 and digest and digest.lower() != expected_sha256.lower():
        raise ValueError(
            f"MURA archive SHA-256 mismatch: expected {expected_sha256}, found {digest}"
        )

    with zipfile.ZipFile(archive_path) as archive:
        entries = archive.infolist()
        unsafe = [
            {"name": entry.filename, "reason": unsafe_member_reason(entry.filename)}
            for entry in entries
            if unsafe_member_reason(entry.filename)
        ]
        encrypted = [entry.filename for entry in entries if entry.flag_bits & 0x1]
        lowered: dict[str, list[str]] = {}
        for entry in entries:
            lowered.setdefault(normalize_member(entry.filename).lower(), []).append(entry.filename)
        collisions = [members for members in lowered.values() if len(set(members)) > 1]
        if unsafe:
            raise ValueError(f"unsafe ZIP members detected: {unsafe[:5]}")
        if encrypted:
            raise ValueError(f"encrypted ZIP members are unsupported: {encrypted[:5]}")
        if collisions:
            raise ValueError(f"case-colliding ZIP members detected: {collisions[:5]}")

        archive_members = {normalize_member(entry.filename) for entry in entries if not entry.is_dir()}
        records: list[MuraRecord] = []
        split_summaries: dict[str, dict[str, object]] = {}
        for split in ("train", "valid"):
            paths = image_paths(archive, CSV_PATHS[f"{split}_images"])
            labels = study_labels(archive, CSV_PATHS[f"{split}_studies"])
            if len(paths) != len(set(paths)):
                raise ValueError(f"duplicate image paths in official {split} CSV")
            missing = [path for path in paths if path not in archive_members]
            if missing:
                raise ValueError(f"{split} CSV references missing archive files: {missing[:5]}")
            split_records = [parse_image_record(path, split, labels) for path in paths]
            covered_studies = {record.study_path for record in split_records}
            uncovered = sorted(set(labels) - covered_studies)
            if uncovered:
                raise ValueError(f"{split} labeled studies without images: {uncovered[:5]}")
            records.extend(split_records)
            split_summaries[split] = {
                "images": len(split_records),
                "studies": len(covered_studies),
                "patients": len({record.patient_id for record in split_records}),
                "positive_images": sum(record.label for record in split_records),
                "negative_images": sum(1 - record.label for record in split_records),
                "positive_studies": sum(labels.values()),
                "negative_studies": len(labels) - sum(labels.values()),
                "regions": dict(sorted(Counter(record.region for record in split_records).items())),
            }

        train_patients = {record.patient_id for record in records if record.split == "train"}
        valid_patients = {record.patient_id for record in records if record.split == "valid"}
        overlap = sorted(train_patients & valid_patients)
        if overlap:
            raise ValueError(f"MURA patient overlap across train/valid: {overlap[:10]}")
        image_set = {record.image_path for record in records}
        png_members = {name for name in archive_members if name.lower().endswith(".png")}
        ignored_sidecars = sorted(
            name for name in png_members - image_set
            if verified_appledouble_sidecar(archive, name, image_set)
        )
        image_png_members = png_members - set(ignored_sidecars)
        unreferenced_png = sorted(image_png_members - image_set)
        if unreferenced_png:
            raise ValueError(f"archive PNG files absent from official image CSVs: {unreferenced_png[:5]}")

        report: dict[str, object] = {
            "schema_version": 1,
            "audited_at": datetime.now(timezone.utc).isoformat(),
            "archive": str(archive_path),
            "archive_bytes": archive_path.stat().st_size,
            "archive_sha256": digest,
            "expected_sha256": expected_sha256 or None,
            "archive_entries": len(entries),
            "png_entries": len(image_png_members),
            "png_name_entries_including_metadata": len(png_members),
            "ignored_appledouble_sidecar_count": len(ignored_sidecars),
            "ignored_appledouble_sidecars": ignored_sidecars,
            "sidecar_policy": "Only structurally verified AppleDouble v2 metadata belonging to a CSV-referenced image is excluded from the image index; original ZIP unchanged.",
            "encrypted_entries": 0,
            "unsafe_path_entries": 0,
            "case_collisions": 0,
            "splits": split_summaries,
            "patient_overlap_train_valid": 0,
            "official_test_in_archive": False,
            "regions": list(REGIONS),
            "label_semantics": "study-level normal/abnormal; not fracture-specific and not lesion-localized",
            "license_gate": "Stanford research terms acknowledgement required by training entrypoint",
            "references": [
                "https://aimi.stanford.edu/datasets/mura-msk-xrays",
                "https://doi.org/10.71718/cwh3-0p32",
                "https://arxiv.org/abs/1712.06957",
            ],
        }
    return report, records


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-sha256", default=EXPECTED_SHA256)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--skip-sha256", action="store_true")
    args = parser.parse_args()
    report, records = audit_archive(
        args.archive,
        expected_sha256=args.expected_sha256,
        compute_sha256=not args.skip_sha256,
    )
    payload = {
        "audit": report,
        "record_count": len(records),
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(payload, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
