"""Dependency-light, local-only dashboard for MedAI Brain and Wrist assistants."""

from __future__ import annotations

import cgi
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import threading
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse


ROOT = Path(__file__).resolve().parents[1]
DASHBOARD_ROOT = Path(__file__).resolve().parent
STATIC_ROOT = DASHBOARD_ROOT / "static"
RUNTIME_ROOT = DASHBOARD_ROOT / "runtime"
ALLOWED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".dcm"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
JOBS: dict[str, dict] = {}
JOBS_LOCK = threading.Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def safe_token(value: str, fallback: str = "DEMO") -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(value or "").strip()).strip(".-")
    return cleaned[:64] or fallback


def build_command(modality: str, input_dir: Path, output_dir: Path, case_ref: str, device: str) -> list[str]:
    if modality == "brain":
        script = ROOT / "brain/scripts/brain_local_assistant_upgraded.py"
        return [
            sys.executable, str(script), "--input", str(input_dir), "--output", str(output_dir),
            "--device", safe_token(device, "cpu"), "--patient", safe_token(case_ref, "BRAIN-DEMO"),
        ]
    if modality == "wrist":
        script = ROOT / "wrist/scripts/wrist_local_assistant_upgraded.py"
        return [
            sys.executable, str(script), "--input", str(input_dir), "--output", str(output_dir),
            "--device", safe_token(device, "cpu"), "--patient", safe_token(case_ref, "WRIST-DEMO"),
        ]
    raise ValueError("modality must be brain or wrist")


def public_job(job: dict) -> dict:
    return {key: value for key, value in job.items() if key not in {"job_dir", "process"}}


def allowed_artifact_path(relative_path: str) -> bool:
    normalized = relative_path.replace("\\", "/").lstrip("/")
    return normalized == "run.log" or normalized.startswith("output/")


def run_job(job_id: str) -> None:
    with JOBS_LOCK:
        job = JOBS[job_id]
        job["status"] = "running"
        job["started_at"] = utc_now()
    log_path = Path(job["job_dir"]) / "run.log"
    try:
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            completed = subprocess.run(
                job["command"],
                cwd=ROOT,
                stdout=log,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
                env={**os.environ, "PYTHONUNBUFFERED": "1"},
            )
        artifacts = []
        output_dir = Path(job["job_dir"]) / "output"
        for path in output_dir.rglob("*"):
            if path.is_file() and path.stat().st_size <= 100 * 1024 * 1024:
                artifacts.append(
                    {
                        "name": path.name,
                        "relative_path": path.relative_to(Path(job["job_dir"])).as_posix(),
                        "url": f"/api/jobs/{job_id}/artifacts/{path.relative_to(Path(job['job_dir'])).as_posix()}",
                        "kind": path.suffix.lower().lstrip("."),
                    }
                )
        with JOBS_LOCK:
            job["return_code"] = completed.returncode
            job["status"] = "completed" if completed.returncode == 0 else "failed"
            job["finished_at"] = utc_now()
            job["artifacts"] = artifacts
            job["log_url"] = f"/api/jobs/{job_id}/artifacts/run.log"
    except Exception as exc:
        with JOBS_LOCK:
            job["status"] = "failed"
            job["finished_at"] = utc_now()
            job["error"] = f"{type(exc).__name__}: {exc}"


class Handler(BaseHTTPRequestHandler):
    server_version = "MedAILocalDashboard/1.0"

    def log_message(self, fmt: str, *args) -> None:
        print(f"[dashboard] {self.address_string()} {fmt % args}")

    def _json(self, status: int, payload: dict | list) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _file(self, path: Path) -> None:
        if not path.is_file():
            self.send_error(404)
            return
        raw = path.read_bytes()
        content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path in {"/", "/index.html"}:
            self._file(STATIC_ROOT / "index.html")
            return
        if parsed.path.startswith("/static/"):
            candidate = (STATIC_ROOT / unquote(parsed.path.removeprefix("/static/"))).resolve()
            if STATIC_ROOT.resolve() not in candidate.parents:
                self.send_error(403)
                return
            self._file(candidate)
            return
        if parsed.path == "/api/status":
            self._json(200, {
                "status": "ok",
                "local_only": True,
                "modalities": ["brain", "wrist"],
                "research_only": True,
            })
            return
        if parsed.path == "/api/jobs":
            with JOBS_LOCK:
                jobs = [public_job(item) for item in JOBS.values()]
            self._json(200, jobs[-25:])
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
        if urlparse(self.path).path != "/api/jobs":
            self.send_error(404)
            return
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0 or content_length > MAX_UPLOAD_BYTES:
            self._json(413, {"error": "upload must be between 1 byte and 25 MB"})
            return
        form = cgi.FieldStorage(
            fp=self.rfile,
            headers=self.headers,
            environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": self.headers.get("Content-Type", "")},
        )
        modality = str(form.getfirst("modality", "")).lower()
        case_ref = safe_token(form.getfirst("case_ref", ""), "DEMO-CASE")
        device = str(form.getfirst("device", "cpu")).lower()
        upload = form["image"] if "image" in form else None
        if modality not in {"brain", "wrist"} or device not in {"cpu", "0"}:
            self._json(400, {"error": "invalid modality or device"})
            return
        if upload is None or not getattr(upload, "filename", ""):
            self._json(400, {"error": "image is required"})
            return
        suffix = Path(upload.filename).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            self._json(400, {"error": f"unsupported file type: {suffix}"})
            return

        job_id = str(uuid.uuid4())
        job_dir = RUNTIME_ROOT / job_id
        input_dir = job_dir / "input"
        output_dir = job_dir / "output"
        input_dir.mkdir(parents=True, exist_ok=False)
        output_dir.mkdir(parents=True, exist_ok=False)
        target = input_dir / f"scan{suffix}"
        with target.open("wb") as handle:
            shutil.copyfileobj(upload.file, handle, length=1024 * 1024)
        if target.stat().st_size > MAX_UPLOAD_BYTES:
            shutil.rmtree(job_dir)
            self._json(413, {"error": "file exceeds 25 MB"})
            return

        command = build_command(modality, input_dir, output_dir, case_ref, device)
        job = {
            "id": job_id,
            "modality": modality,
            "case_ref": case_ref,
            "device": device,
            "status": "queued",
            "created_at": utc_now(),
            "job_dir": str(job_dir),
            "command": command,
            "artifacts": [],
        }
        with JOBS_LOCK:
            JOBS[job_id] = job
        threading.Thread(target=run_job, args=(job_id,), daemon=True).start()
        self._json(202, public_job(job))


def main() -> None:
    RUNTIME_ROOT.mkdir(parents=True, exist_ok=True)
    host, port = "127.0.0.1", 8765
    print(f"MedAI local dashboard: http://{host}:{port}")
    print("Research use only. Keep this terminal open; press Ctrl+C to stop.")
    ThreadingHTTPServer((host, port), Handler).serve_forever()


if __name__ == "__main__":
    # Backward-compatible entry point. The governed app lives in app_server;
    # keep the legacy helpers importable for old tests and integrations.
    from app_server import main as app_main

    raise SystemExit(app_main())
