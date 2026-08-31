"""Normalize raster, TIFF, and DICOM uploads to metadata-free 8-bit PNG files.

The active Brain/Wrist pipelines consume ordinary image files through OpenCV.
This adapter makes the accepted web formats honest and deterministic while
keeping raw DICOM/TIFF files outside the model input directory.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps, ImageSequence


RASTER_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
DICOM_EXTENSIONS = {".dcm", ".dicom"}
MAX_OUTPUT_FRAMES = 200
MAX_FRAME_PIXELS = 100_000_000
MAX_DICOM_PIXELS = 250_000_000
Image.MAX_IMAGE_PIXELS = MAX_FRAME_PIXELS
warnings.simplefilter("error", Image.DecompressionBombWarning)


class NormalizationError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _finite_range(array: np.ndarray, *, robust: bool) -> tuple[float, float]:
    finite = np.asarray(array, dtype=np.float64)
    finite = finite[np.isfinite(finite)]
    if not finite.size:
        raise NormalizationError("Pixel data contains no finite values")
    if robust and finite.size > 100:
        low, high = np.percentile(finite, [0.5, 99.5])
    else:
        low, high = float(finite.min()), float(finite.max())
    if not math.isfinite(low) or not math.isfinite(high):
        raise NormalizationError("Pixel range is not finite")
    return float(low), float(high)


def to_uint8(array: np.ndarray, *, invert: bool = False, robust: bool = True) -> np.ndarray:
    """Map grayscale or RGB-like arrays to uint8 without wrapping 16-bit values."""
    source = np.asarray(array)
    if source.ndim not in {2, 3}:
        raise NormalizationError(f"Unsupported frame dimensions: {source.shape}")
    if source.ndim == 3 and source.shape[-1] not in {3, 4}:
        raise NormalizationError(f"Unsupported color frame shape: {source.shape}")
    if source.shape[0] * source.shape[1] > MAX_FRAME_PIXELS:
        raise NormalizationError(f"Frame exceeds {MAX_FRAME_PIXELS:,} pixels")

    if source.dtype == np.uint8:
        output = source.copy()
    else:
        low, high = _finite_range(source, robust=robust)
        if high <= low:
            output = np.zeros(source.shape, dtype=np.uint8)
        else:
            scaled = (np.nan_to_num(source.astype(np.float64), nan=low) - low) * (255.0 / (high - low))
            output = np.clip(scaled, 0, 255).astype(np.uint8)
    if output.ndim == 3 and output.shape[-1] == 4:
        output = output[..., :3]
    if invert:
        output = 255 - output
    return output


def save_png(array: np.ndarray, target: Path) -> None:
    mode = "L" if array.ndim == 2 else "RGB"
    Image.fromarray(array, mode=mode).save(target, format="PNG", optimize=False)


def normalize_raster(path: Path, output_dir: Path, source_index: int, remaining: int) -> tuple[list[str], dict]:
    outputs: list[str] = []
    with Image.open(path) as image:
        declared_frames = int(getattr(image, "n_frames", 1))
        if declared_frames > remaining:
            raise NormalizationError(
                f"{path.suffix.upper()} contains {declared_frames} frames; job limit leaves {remaining}"
            )
        for frame_index, frame in enumerate(ImageSequence.Iterator(image), start=1):
            frame = ImageOps.exif_transpose(frame.copy())
            array = np.asarray(frame)
            if array.ndim == 3 and array.shape[-1] in {3, 4}:
                normalized = to_uint8(array, robust=False)
            elif array.ndim == 2:
                normalized = to_uint8(array, robust=array.dtype != np.uint8)
            else:
                normalized = np.asarray(frame.convert("RGB"), dtype=np.uint8)
            target = output_dir / f"scan_{source_index:03d}_f{frame_index:03d}.png"
            save_png(normalized, target)
            outputs.append(target.name)
    return outputs, {
        "decoder": "Pillow",
        "declared_frames": declared_frames,
        "metadata_stripped": True,
    }


def _dicom_frames(pixel_array: np.ndarray, number_of_frames: int, samples_per_pixel: int) -> list[np.ndarray]:
    array = np.asarray(pixel_array)
    if number_of_frames > 1:
        if array.shape[0] != number_of_frames:
            raise NormalizationError(
                f"DICOM NumberOfFrames={number_of_frames} but pixel array shape is {array.shape}"
            )
        return [array[index] for index in range(number_of_frames)]
    if samples_per_pixel > 1 and array.ndim == 3:
        return [array]
    if array.ndim == 2:
        return [array]
    if array.ndim == 3 and array.shape[0] == 1:
        return [array[0]]
    raise NormalizationError(f"Unsupported single-frame DICOM shape: {array.shape}")


def normalize_dicom(path: Path, output_dir: Path, source_index: int, remaining: int) -> tuple[list[str], dict]:
    try:
        import pydicom
        from pydicom.pixels import apply_modality_lut, apply_voi_lut
    except ImportError as exc:
        raise NormalizationError("DICOM support requires pydicom[pixeldata]>=3.0.2") from exc

    try:
        dataset = pydicom.dcmread(path, force=False)
    except Exception as exc:
        raise NormalizationError(f"Invalid DICOM file: {exc}") from exc
    rows = int(getattr(dataset, "Rows", 0) or 0)
    columns = int(getattr(dataset, "Columns", 0) or 0)
    number_of_frames = int(getattr(dataset, "NumberOfFrames", 1) or 1)
    samples_per_pixel = int(getattr(dataset, "SamplesPerPixel", 1) or 1)
    if rows <= 0 or columns <= 0:
        raise NormalizationError("DICOM Rows/Columns are missing")
    if rows * columns * number_of_frames > MAX_DICOM_PIXELS:
        raise NormalizationError(f"DICOM exceeds {MAX_DICOM_PIXELS:,} decoded pixels")
    if number_of_frames > remaining:
        raise NormalizationError(
            f"DICOM contains {number_of_frames} frames; job limit leaves {remaining}"
        )
    try:
        pixels = dataset.pixel_array
    except Exception as exc:
        transfer_syntax = str(getattr(getattr(dataset, "file_meta", None), "TransferSyntaxUID", "unknown"))
        raise NormalizationError(
            f"DICOM pixel decoder failed for transfer syntax {transfer_syntax}: {exc}"
        ) from exc

    color = samples_per_pixel > 1
    voi_applied = False
    if not color:
        try:
            pixels = apply_modality_lut(pixels, dataset)
        except Exception:
            pass
        if hasattr(dataset, "WindowCenter") or hasattr(dataset, "VOILUTSequence"):
            try:
                pixels = apply_voi_lut(pixels, dataset)
                voi_applied = True
            except Exception:
                voi_applied = False
    frames = _dicom_frames(pixels, number_of_frames, samples_per_pixel)
    invert = str(getattr(dataset, "PhotometricInterpretation", "")).upper() == "MONOCHROME1"
    outputs: list[str] = []
    for frame_index, frame in enumerate(frames, start=1):
        normalized = to_uint8(frame, invert=invert, robust=not voi_applied and not color)
        target = output_dir / f"scan_{source_index:03d}_f{frame_index:03d}.png"
        save_png(normalized, target)
        outputs.append(target.name)

    file_meta = getattr(dataset, "file_meta", None)
    return outputs, {
        "decoder": f"pydicom {pydicom.__version__}",
        "modality": str(getattr(dataset, "Modality", "")),
        "sop_class_uid": str(getattr(dataset, "SOPClassUID", "")),
        "transfer_syntax_uid": str(getattr(file_meta, "TransferSyntaxUID", "")),
        "photometric_interpretation": str(getattr(dataset, "PhotometricInterpretation", "")),
        "rows": rows,
        "columns": columns,
        "declared_frames": number_of_frames,
        "window_or_voi_lut_applied": voi_applied,
        "monochrome1_inverted": invert,
        "metadata_stripped": True,
        "identifying_tags_retained": False,
    }


def normalize_directory(input_dir: Path, output_dir: Path, manifest_path: Path) -> dict:
    input_dir = input_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    sources = sorted(path for path in input_dir.iterdir() if path.is_file())
    if not sources:
        raise NormalizationError("No uploaded files found")
    records: list[dict] = []
    output_count = 0
    for source_index, source in enumerate(sources, start=1):
        suffix = source.suffix.lower()
        remaining = MAX_OUTPUT_FRAMES - output_count
        if remaining <= 0:
            raise NormalizationError(f"Job exceeds {MAX_OUTPUT_FRAMES} normalized frames")
        if suffix in DICOM_EXTENSIONS:
            outputs, details = normalize_dicom(source, output_dir, source_index, remaining)
            source_type = "dicom"
        elif suffix in RASTER_EXTENSIONS:
            outputs, details = normalize_raster(source, output_dir, source_index, remaining)
            source_type = "tiff" if suffix in {".tif", ".tiff"} else "raster"
        else:
            raise NormalizationError(f"Unsupported source extension: {suffix}")
        output_count += len(outputs)
        records.append(
            {
                "input_index": source_index,
                "source_type": source_type,
                "source_extension": suffix,
                "source_sha256": sha256_file(source),
                "output_files": outputs,
                **details,
            }
        )

    manifest = {
        "schema_version": "1.0",
        "purpose": "MedAI model-input normalization; not diagnostic DICOM rendering",
        "source_count": len(sources),
        "output_frame_count": output_count,
        "output_format": "metadata-free 8-bit PNG",
        "raw_upload_retention": "raw staging files are deleted after normalization",
        "records": records,
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize MedAI web uploads to metadata-free PNG files.")
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        manifest = normalize_directory(args.input, args.output, args.manifest)
    except Exception as exc:
        print(f"[INPUT ERROR] {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(
        f"[INPUT] normalized {manifest['source_count']} source files "
        f"to {manifest['output_frame_count']} metadata-free PNG frames"
    )
    print(f"[INPUT] manifest: {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
