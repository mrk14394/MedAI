"""Local-only web and desktop application for governed MedAI inference."""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import mimetypes
import os
import re
import secrets
import shutil
import subprocess
import sys
import threading
import uuid
import webbrowser
from dataclasses import dataclass
from datetime import datetime, timezone
from email import policy
from email.parser import BytesParser
from functools import lru_cache
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse
from urllib.request import urlopen


APP_NAME = "MedAI Local Review"
APP_VERSION = "1.1.0"
HOST = "127.0.0.1"
DEFAULT_PORT = 8765
ALLOWED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".bmp", ".webp",
    ".tif", ".tiff", ".dcm", ".dicom",
}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_REQUEST_BYTES = 100 * 1024 * 1024
MAX_FILES_PER_JOB = 50

SOURCE_DASHBOARD_ROOT = Path(__file__).resolve().parent
FROZEN = bool(getattr(sys, "frozen", False))
BUNDLE_ROOT = Path(getattr(sys, "_MEIPASS", SOURCE_DASHBOARD_ROOT.parent))
STATIC_ROOT = (BUNDLE_ROOT / "dashboard/static") if FROZEN else (SOURCE_DASHBOARD_ROOT / "static")


def _looks_like_project_root(path: Path) -> bool:
    return (
        (path / "shared/MODEL_REGISTRY.json").is_file()
        and (path / "brain/scripts/brain_local_assistant_upgraded.py").is_file()
        and (path / "wrist/scripts/wrist_local_assistant_upgraded.py").is_file()
    )


def discover_project_root(explicit: str | Path | None = None) -> Path:
    """Find the MedAI checkout without relying on a machine-specific drive."""
    candidates: list[Path] = []
    if explicit:
        candidates.append(Path(explicit).expanduser())
    if os.environ.get("MEDAI_HOME"):
        candidates.append(Path(os.environ["MEDAI_HOME"]).expanduser())
    candidates.extend([Path.cwd(), SOURCE_DASHBOARD_ROOT.parent])
    if FROZEN:
        executable_dir = Path(sys.executable).resolve().parent
        candidates.extend([executable_dir, *executable_dir.parents])
    candidates.extend(Path.cwd().resolve().parents)

    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if _looks_like_project_root(resolved):
            return resolved
    return Path(explicit).resolve() if explicit else SOURCE_DASHBOARD_ROOT.parent


def default_runtime_root() -> Path:
    if os.environ.get("MEDAI_RUNTIME_DIR"):
        return Path(os.environ["MEDAI_RUNTIME_DIR"]).expanduser().resolve()
    if FROZEN:
        local_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
        return local_data / "MedAI" / "runtime"
    return SOURCE_DASHBOARD_ROOT / "runtime"


ROOT = discover_project_root()
RUNTIME_ROOT = default_runtime_root()
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()
INFERENCE_LOCK = threading.Lock()
LOGGER = logging.getLogger("medai.dashboard")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_token(value: str, fallback: str = "DEMO") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(value or "").strip()).strip(".-")
    return cleaned[:64] or fallback


def resolve_inference_python(root: Path | None = None) -> Path | None:
    root = root or ROOT
    candidates: list[Path] = []
    if os.environ.get("MEDAI_PYTHON"):
        candidates.append(Path(os.environ["MEDAI_PYTHON"]).expanduser())
    if not FROZEN:
        candidates.append(Path(sys.executable))
    candidates.extend(
        [
            Path.home() / ".cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe",
            root / "venv/Scripts/python.exe",
            root / ".venv/Scripts/python.exe",
            root / "venv/bin/python",
            root / ".venv/bin/python",
        ]
    )
    system_python = shutil.which("python") or shutil.which("python3")
    if system_python:
        candidates.append(Path(system_python))
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    return None


def build_command(
    modality: str,
    input_dir: Path,
    output_dir: Path,
    case_ref: str,
    device: str,
    *,
    root: Path | None = None,
    python_executable: Path | None = None,
) -> list[str]:
    root = root or ROOT
    python_executable = python_executable or resolve_inference_python(root)
    if python_executable is None:
        raise RuntimeError("No inference Python found. Set MEDAI_PYTHON or create venv/.")
    scripts = {
        "brain": root / "brain/scripts/brain_local_assistant_upgraded.py",
        "wrist": root / "wrist/scripts/wrist_local_assistant_upgraded.py",
        "anatomy": root / "anatomy/scripts/anatomy_local_assistant.py",
    }
    if modality not in scripts:
        raise ValueError("modality must be brain, wrist, or anatomy")
    script = scripts[modality]
    if not script.is_file():
        raise RuntimeError(f"Inference script is missing: {script.name}")
    return [
        str(python_executable),
        str(script),
        "--input",
        str(input_dir),
        "--output",
        str(output_dir),
        "--device",
        safe_token(device, "cpu"),
        "--patient",
        safe_token(case_ref, f"{modality.upper()}-DEMO"),
    ]


def _resolve_weight(root: Path, weight: str) -> Path:
    path = Path(weight)
    return path if path.is_absolute() else root / "shared" / path


def module_catalog(root: Path | None = None) -> list[dict]:
    """Return governed module readiness; tooling does not imply clinical validity."""
    root = root or ROOT
    audit_modules: dict = {}
    try:
        audit_modules = json.loads((root / "MEDAI_CAPABILITY_AUDIT.json").read_text(encoding="utf-8"))["modules"]
    except (OSError, KeyError, TypeError, json.JSONDecodeError):
        pass
    try:
        registry = json.loads((root / "shared/MODEL_REGISTRY.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        registry = {"active_models": {}, "models": {}}

    definitions = {
        "brain": {
            "label": "Brain tumor · MRI",
            "roles": ["brain_detection_primary", "brain_classification_primary"],
            "script": "brain/scripts/brain_local_assistant_upgraded.py",
        },
        "wrist": {
            "label": "Wrist fracture · X-ray",
            "roles": ["wrist_detection_primary"],
            "script": "wrist/scripts/wrist_local_assistant_upgraded.py",
        },
        "anatomy": {
            "label": "Anatomy fracture · experimental X-ray",
            "roles": [],
            "candidate_roles": ["anatomy_detection_experimental"],
            "script": "anatomy/scripts/anatomy_local_assistant.py",
        },
    }
    catalog: list[dict] = []
    inference_python = resolve_inference_python(root)
    normalization_issue = normalizer_runtime_issue(root)
    for module, definition in definitions.items():
        issues: list[str] = []
        if not (root / definition["script"]).is_file():
            issues.append("inference script missing")
        if inference_python is None:
            issues.append("inference Python missing")
        if normalization_issue:
            issues.append(normalization_issue)
        for role in definition["roles"]:
            model_name = registry.get("active_models", {}).get(role)
            model = registry.get("models", {}).get(model_name, {})
            weight = model.get("weights", {}).get("pt")
            if not model_name or not weight or not _resolve_weight(root, weight).is_file():
                issues.append(f"active weight unavailable: {role}")
        for role in definition.get("candidate_roles", []):
            model_name = registry.get("candidate_models", {}).get(role)
            model = registry.get("models", {}).get(model_name, {})
            weight = model.get("weights", {}).get("pt")
            if not model_name or not weight or not _resolve_weight(root, weight).is_file():
                issues.append(f"candidate weight unavailable: {role}")
        audit = audit_modules.get(module, {})
        score = audit.get("parity_score") or {}
        ready_status = "experimental" if module == "anatomy" else "ready"
        catalog.append(
            {
                "id": module,
                "label": definition["label"],
                "enabled": not issues,
                "status": ready_status if not issues else "setup_required",
                "stage": audit.get("declared_tooling_stage", "research workflow"),
                "capabilities": score.get("available"),
                "capability_target": score.get("target"),
                "decision": audit.get("governance_decision", "Research use only"),
                "issues": issues,
            }
        )

    catalog.append(
        {
            "id": "tumor",
            "label": "Tumor / Medical5 · legacy",
            "enabled": False,
            "status": "legacy",
            "stage": "superseded by Brain",
            "capabilities": None,
            "capability_target": None,
            "decision": "Deprecated model; excluded from active inference",
            "issues": ["Use the governed Brain workflow instead"],
        }
    )
    return catalog


def public_job(job: dict) -> dict:
    private = {"job_dir", "staging_dir", "process", "command", "normalizer_command"}
    return {key: value for key, value in job.items() if key not in private}


def allowed_artifact_path(relative_path: str) -> bool:
    normalized = relative_path.replace("\\", "/").lstrip("/")
    return normalized == "run.log" or normalized.startswith("output/")


def persist_job(job: dict) -> None:
    job_dir = Path(job["job_dir"])
    job_dir.mkdir(parents=True, exist_ok=True)
    target = job_dir / "job.json"
    temporary = job_dir / "job.json.tmp"
    temporary.write_text(json.dumps(public_job(job), ensure_ascii=False, indent=2), encoding="utf-8")
    temporary.replace(target)


def load_persisted_jobs() -> None:
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    recovered: dict[str, dict] = {}
    for metadata in RUNTIME_ROOT.glob("*/job.json"):
        try:
            payload = json.loads(metadata.read_text(encoding="utf-8"))
            job_id = str(payload["id"])
            if job_id != metadata.parent.name or not re.fullmatch(r"[A-Za-z0-9-]+", job_id):
                continue
            if payload.get("status") in {"queued", "running"}:
                payload.update(
                    status="interrupted",
                    finished_at=utc_now(),
                    error="Application stopped before this job completed.",
                )
            payload["job_dir"] = str(metadata.parent)
            payload["command"] = []
            recovered[job_id] = payload
        except (OSError, KeyError, TypeError, json.JSONDecodeError):
            LOGGER.warning("Ignoring invalid persisted job metadata: %s", metadata)
    with JOBS_LOCK:
        JOBS.clear()
        JOBS.update(recovered)


def update_job(job_id: str, **changes) -> dict:
    with JOBS_LOCK:
        job = JOBS[job_id]
        job.update(changes)
        snapshot = dict(job)
    persist_job(snapshot)
    return snapshot


def inference_environment(root: Path) -> dict[str, str]:
    env = dict(os.environ)
    python_paths = [root, root / "shared/pydeps", root / "shared/pydeps_cuda"]
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join(
        [str(path) for path in python_paths if path.exists()] + ([existing] if existing else [])
    )
    env.update(PYTHONUNBUFFERED="1", PYTHONUTF8="1", MPLBACKEND="Agg")
    return env


@lru_cache(maxsize=4)
def normalizer_runtime_issue(root: Path) -> str | None:
    normalizer = root / "dashboard/normalize_uploads.py"
    if not normalizer.is_file():
        return "input normalizer missing"
    python_executable = resolve_inference_python(root)
    if python_executable is None:
        return "normalization Python missing"
    try:
        completed = subprocess.run(
            [
                str(python_executable),
                "-c",
                "import numpy; import pydicom; import pylibjpeg; import gdcm; from PIL import Image",
            ],
            cwd=root,
            env=inference_environment(root),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
            creationflags=subprocess.CREATE_NO_WINDOW if FROZEN and os.name == "nt" else 0,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "DICOM/TIFF decoder preflight failed"
    if completed.returncode != 0:
        return "DICOM/TIFF decoders missing; install requirements.txt"
    return None


def collect_artifacts(job_id: str, job_dir: Path) -> list[dict]:
    artifacts: list[dict] = []
    output_dir = job_dir / "output"
    for path in sorted(output_dir.rglob("*")):
        if not path.is_file() or path.stat().st_size > 100 * 1024 * 1024:
            continue
        relative = path.relative_to(job_dir).as_posix()
        artifacts.append(
            {
                "name": path.name,
                "relative_path": relative,
                "url": f"/api/jobs/{job_id}/artifacts/{relative}",
                "kind": path.suffix.lower().lstrip("."),
                "size_bytes": path.stat().st_size,
            }
        )
    return artifacts


def run_job(job_id: str) -> None:
    with INFERENCE_LOCK:
        with JOBS_LOCK:
            job = JOBS[job_id]
            command = list(job["command"])
            normalizer_command = list(job["normalizer_command"])
            job_dir = Path(job["job_dir"])
            staging_dir = Path(job["staging_dir"])
        update_job(job_id, status="preprocessing", started_at=utc_now())
        LOGGER.info("[input] normalizing job=%s files=%s", job_id, len(job["source_files"]))
        log_path = job_dir / "run.log"
        try:
            creation_flags = subprocess.CREATE_NO_WINDOW if FROZEN and os.name == "nt" else 0
            with log_path.open("w", encoding="utf-8", errors="replace") as log:
                log.write("[MedAI] Normalizing uploads and removing embedded metadata...\n")
                log.flush()
                normalized = subprocess.run(
                    normalizer_command,
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    text=True,
                    env=inference_environment(ROOT),
                    creationflags=creation_flags,
                    check=False,
                )
                shutil.rmtree(staging_dir, ignore_errors=True)
                if normalized.returncode != 0:
                    raise RuntimeError(
                        f"Input normalization failed with code {normalized.returncode}. "
                        "Open the run log for DICOM/TIFF decoder details."
                    )
                update_job(job_id, status="running")
                LOGGER.info("[input] normalized job=%s", job_id)
                LOGGER.info("[inference] started job=%s modality=%s", job_id, job["modality"])
                log.write("[MedAI] Input normalization complete; starting inference...\n")
                log.flush()
                process = subprocess.Popen(
                    command,
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    text=True,
                    env=inference_environment(ROOT),
                    creationflags=creation_flags,
                )
                with JOBS_LOCK:
                    JOBS[job_id]["process"] = process
                return_code = process.wait()
            artifacts = collect_artifacts(job_id, job_dir)
            status = "completed" if return_code == 0 and artifacts else "failed"
            error = None if status == "completed" else (
                f"Inference exited with code {return_code}. Open the run log for details."
                if return_code
                else "Inference finished without producing review artifacts."
            )
            update_job(
                job_id,
                return_code=return_code,
                status=status,
                error=error,
                finished_at=utc_now(),
                artifacts=artifacts,
                log_url=f"/api/jobs/{job_id}/artifacts/run.log",
                process=None,
            )
            LOGGER.info("[inference] finished job=%s status=%s code=%s", job_id, status, return_code)
        except Exception as exc:
            shutil.rmtree(staging_dir, ignore_errors=True)
            update_job(
                job_id,
                status="failed",
                finished_at=utc_now(),
                error=f"{type(exc).__name__}: {exc}",
                process=None,
            )
            LOGGER.exception("[inference] failed job=%s", job_id)


def stop_active_jobs() -> None:
    with JOBS_LOCK:
        processes = [job.get("process") for job in JOBS.values()]
    for process in processes:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


@dataclass(frozen=True)
class UploadedFile:
    filename: str
    content: bytes


def parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], list[UploadedFile]]:
    if "multipart/form-data" not in content_type.lower():
        raise ValueError("Content-Type must be multipart/form-data")
    envelope = (
        f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("utf-8") + body
    )
    message = BytesParser(policy=policy.default).parsebytes(envelope)
    if not message.is_multipart():
        raise ValueError("Malformed multipart form")
    fields: dict[str, str] = {}
    uploads: list[UploadedFile] = []
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        payload = part.get_payload(decode=True) or b""
        filename = part.get_filename()
        if filename is not None and name in {"image", "images"}:
            uploads.append(UploadedFile(filename=filename, content=payload))
        elif filename is None:
            fields[name] = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
    return fields, uploads


def validate_uploads(uploads: list[UploadedFile]) -> None:
    if not uploads:
        raise ValueError("Select at least one image")
    if len(uploads) > MAX_FILES_PER_JOB:
        raise ValueError(f"A job supports at most {MAX_FILES_PER_JOB} images")
    for upload in uploads:
        suffix = Path(upload.filename).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            raise ValueError(f"Unsupported file type: {suffix or '(none)'}")
        if not upload.content:
            raise ValueError(f"Empty file: {Path(upload.filename).name}")
        if len(upload.content) > MAX_UPLOAD_BYTES:
            raise ValueError(f"File exceeds 25 MB: {Path(upload.filename).name}")


class MedAIHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    # Windows SO_REUSEADDR can route requests between two listening processes.
    # Never reuse a clinical-review app port across processes.
    allow_reuse_address = False

    def __init__(self, server_address, handler_class):
        super().__init__(server_address, handler_class)
        self.session_token = secrets.token_urlsafe(32)


class Handler(BaseHTTPRequestHandler):
    server_version = "MedAILocalDashboard/1.0"

    def log_message(self, fmt: str, *args) -> None:
        LOGGER.info("%s %s", self.address_string(), fmt % args)

    def _security_headers(self) -> None:
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data: blob:; style-src 'self'; "
            "script-src 'self'; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'",
        )

    def _json(self, status: int, payload: dict | list) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._security_headers()
        self.end_headers()
        self.wfile.write(raw)

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        size = path.stat().st_size
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(size))
        self._security_headers()
        self.end_headers()
        with path.open("rb") as source:
            shutil.copyfileobj(source, self.wfile, length=1024 * 1024)

    def _authorized(self) -> bool:
        expected = getattr(self.server, "session_token", "")
        supplied = self.headers.get("X-MedAI-Token", "")
        return bool(expected and secrets.compare_digest(expected, supplied))

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            self._file(STATIC_ROOT / "index.html")
            return
        if parsed.path == "/favicon.ico":
            self.send_response(204)
            self._security_headers()
            self.end_headers()
            return
        if parsed.path.startswith("/static/"):
            candidate = (STATIC_ROOT / unquote(parsed.path.removeprefix("/static/"))).resolve()
            if STATIC_ROOT.resolve() not in candidate.parents:
                self.send_error(403)
                return
            self._file(candidate)
            return
        if parsed.path == "/api/status":
            modules = module_catalog(ROOT)
            self._json(
                200,
                {
                    "status": "ok",
                    "name": APP_NAME,
                    "version": APP_VERSION,
                    "local_only": True,
                    "research_only": True,
                    "desktop": FROZEN,
                    "session_token": getattr(self.server, "session_token", ""),
                    "input_formats": ["DICOM", "TIFF", "JPG", "PNG", "BMP", "WebP"],
                    "modules": modules,
                    "ready_modalities": [item["id"] for item in modules if item["enabled"]],
                },
            )
            return
        if parsed.path == "/api/jobs":
            with JOBS_LOCK:
                jobs = sorted(
                    (public_job(item) for item in JOBS.values()),
                    key=lambda item: item.get("created_at", ""),
                )
            self._json(200, jobs[-50:])
            return
        match = re.fullmatch(r"/api/jobs/([A-Za-z0-9-]+)", parsed.path)
        if match:
            with JOBS_LOCK:
                job = JOBS.get(match.group(1))
                payload = public_job(job) if job else None
            self._json(200, payload) if payload else self.send_error(404)
            return
        artifact_match = re.fullmatch(r"/api/jobs/([A-Za-z0-9-]+)/artifacts/(.+)", parsed.path)
        if artifact_match:
            with JOBS_LOCK:
                job = JOBS.get(artifact_match.group(1))
            if not job:
                self.send_error(404)
                return
            relative = unquote(artifact_match.group(2))
            if not allowed_artifact_path(relative):
                self.send_error(403)
                return
            base = Path(job["job_dir"]).resolve()
            candidate = (base / relative).resolve()
            if base != candidate and base not in candidate.parents:
                self.send_error(403)
                return
            self._file(candidate)
            return
        self.send_error(404)

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        if path not in {"/api/jobs", "/api/shutdown"}:
            self.send_error(404)
            return
        if not self._authorized():
            self._json(403, {"error": "Invalid local session token"})
            return
        if path == "/api/shutdown":
            self._json(202, {"status": "stopping"})
            threading.Thread(target=self.server.shutdown, daemon=True).start()
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            content_length = 0
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            self._json(413, {"error": "Request must be between 1 byte and 100 MB"})
            return
        try:
            body = self.rfile.read(content_length)
            fields, uploads = parse_multipart(self.headers.get("Content-Type", ""), body)
            validate_uploads(uploads)
        except ValueError as exc:
            self._json(400, {"error": str(exc)})
            return

        modality = str(fields.get("modality", "")).lower()
        case_ref = safe_token(fields.get("case_ref", ""), "DEMO-CASE")
        device = str(fields.get("device", "cpu")).lower()
        modules = {item["id"]: item for item in module_catalog(ROOT)}
        if modality not in {"brain", "wrist", "anatomy"} or device not in {"cpu", "0"}:
            self._json(400, {"error": "Invalid modality or device"})
            return
        if not modules[modality]["enabled"]:
            self._json(
                503,
                {"error": "Module is not ready", "issues": modules[modality]["issues"]},
            )
            return

        job_id = str(uuid.uuid4())
        job_dir = RUNTIME_ROOT / job_id
        staging_dir = job_dir / "staging"
        input_dir = job_dir / "input"
        output_dir = job_dir / "output"
        staging_dir.mkdir(parents=True, exist_ok=False)
        input_dir.mkdir(parents=True, exist_ok=False)
        output_dir.mkdir(parents=True, exist_ok=False)
        source_files: list[dict] = []
        try:
            for index, upload in enumerate(uploads, start=1):
                suffix = Path(upload.filename).suffix.lower()
                target = staging_dir / f"upload_{index:03d}{suffix}"
                target.write_bytes(upload.content)
                source_files.append(
                    {
                        "input_index": index,
                        "source_format": suffix.lstrip("."),
                        "size_bytes": len(upload.content),
                        "sha256": hashlib.sha256(upload.content).hexdigest(),
                    }
                )
            command = build_command(modality, input_dir, output_dir, case_ref, device)
            python_executable = Path(command[0])
            normalizer_command = [
                str(python_executable),
                str(ROOT / "dashboard/normalize_uploads.py"),
                "--input",
                str(staging_dir),
                "--output",
                str(input_dir),
                "--manifest",
                str(output_dir / "input_normalization_manifest.json"),
            ]
        except Exception as exc:
            shutil.rmtree(job_dir, ignore_errors=True)
            self._json(500, {"error": f"Could not prepare inference: {exc}"})
            return

        job = {
            "id": job_id,
            "modality": modality,
            "case_ref": case_ref,
            "device": device,
            "status": "queued",
            "created_at": utc_now(),
            "job_dir": str(job_dir),
            "staging_dir": str(staging_dir),
            "command": command,
            "normalizer_command": normalizer_command,
            "source_files": source_files,
            "artifacts": [],
        }
        with JOBS_LOCK:
            JOBS[job_id] = job
        persist_job(job)
        LOGGER.info("[inference] queued job=%s modality=%s files=%s", job_id, modality, len(uploads))
        threading.Thread(target=run_job, args=(job_id,), daemon=True).start()
        self._json(202, public_job(job))


def configure_logging() -> Path:
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    log_path = RUNTIME_ROOT / "medai-app.log"
    LOGGER.setLevel(logging.INFO)
    if not LOGGER.handlers:
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        LOGGER.addHandler(file_handler)
        if not FROZEN:
            console = logging.StreamHandler()
            console.setFormatter(formatter)
            LOGGER.addHandler(console)
    return log_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the local-only MedAI web/desktop app.")
    parser.add_argument("--port", type=int, default=int(os.environ.get("MEDAI_PORT", DEFAULT_PORT)))
    parser.add_argument("--no-browser", action="store_true", help="Do not open the default browser")
    parser.add_argument("--project-root", default=None, help="MedAI checkout containing models and workflows")
    parser.add_argument("--runtime-dir", default=None, help="Local directory for uploads, logs, and results")
    parser.add_argument("--version", action="version", version=f"%(prog)s {APP_VERSION}")
    return parser.parse_args(argv)


def existing_app_url(port: int) -> str | None:
    url = f"http://{HOST}:{port}"
    try:
        with urlopen(f"{url}/api/status", timeout=0.5) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception:
        return None
    if payload.get("name") == APP_NAME and payload.get("version") == APP_VERSION:
        return url
    return None


def bind_server(preferred_port: int) -> MedAIHTTPServer:
    for port in range(preferred_port, min(preferred_port + 20, 65536)):
        try:
            return MedAIHTTPServer((HOST, port), Handler)
        except OSError:
            LOGGER.warning("[app] port %s unavailable", port)
    raise OSError(f"No available localhost port in range {preferred_port}-{preferred_port + 19}")


def main(argv: list[str] | None = None) -> int:
    global ROOT, RUNTIME_ROOT
    args = parse_args(argv)
    if not 1 <= args.port <= 65535:
        raise SystemExit("--port must be between 1 and 65535")
    if args.project_root:
        ROOT = discover_project_root(args.project_root)
    if args.runtime_dir:
        RUNTIME_ROOT = Path(args.runtime_dir).expanduser().resolve()

    log_path = configure_logging()
    load_persisted_jobs()
    LOGGER.info("[app] starting version=%s frozen=%s", APP_VERSION, FROZEN)
    LOGGER.info("[app] project root ready=%s", _looks_like_project_root(ROOT))
    LOGGER.info("[app] runtime initialized")
    running_url = existing_app_url(args.port)
    if running_url:
        LOGGER.info("[app] existing instance found at %s", running_url)
        if not args.no_browser:
            webbrowser.open(running_url)
        return 0
    server = bind_server(args.port)
    url = f"http://{HOST}:{server.server_address[1]}"
    LOGGER.info("[app] web server healthy at %s", url)
    if not args.no_browser:
        opener = threading.Timer(0.35, lambda: webbrowser.open(url))
        opener.daemon = True
        opener.start()
    if not FROZEN:
        print(f"{APP_NAME}: {url}")
        print(f"App log: {log_path}")
        print("Research use only. Press Ctrl+C to stop.")
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        LOGGER.info("[app] interrupted")
    finally:
        server.server_close()
        stop_active_jobs()
        LOGGER.info("[app] stopped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
