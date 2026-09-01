"""MedAI Model Registry — single source of truth for all pipeline model paths.

Usage (in any pipeline script):
    from model_registry import registry

    model_path = registry.model_path("brain_detection_primary")   # → absolute Path
    model_info = registry.info("brain_merged_v3s")                # → full metadata dict
    registry.print_summary()                                       # → human-readable table
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional


_REGISTRY_FILE = Path(__file__).resolve().parent / "MODEL_REGISTRY.json"


class ModelRegistry:
    def __init__(self, registry_path: Path = _REGISTRY_FILE) -> None:
        self._path = registry_path
        self._data: dict = {}
        self._load()

    def _load(self) -> None:
        if not self._path.exists():
            raise FileNotFoundError(f"MODEL_REGISTRY.json not found at {self._path}")
        with self._path.open(encoding="utf-8") as f:
            self._data = json.load(f)

    def reload(self) -> None:
        """Reload registry from disk (useful if file was edited)."""
        self._load()

    # ------------------------------------------------------------------
    # Core accessors
    # ------------------------------------------------------------------

    def active_model_name(self, role: str) -> str:
        """Return the active model name for a pipeline role."""
        active = self._data.get("active_models", {})
        if role not in active:
            raise KeyError(
                f"Role '{role}' not found in MODEL_REGISTRY.json active_models.\n"
                f"Available roles: {list(active.keys())}"
            )
        return active[role]

    def candidate_model_name(self, role: str) -> str:
        """Return a governed experimental candidate without activating it."""
        candidates = self._data.get("candidate_models", {})
        if role not in candidates:
            raise KeyError(
                f"Role '{role}' not found in MODEL_REGISTRY.json candidate_models.\n"
                f"Available candidate roles: {list(candidates.keys())}"
            )
        return candidates[role]

    def info(self, model_name: str) -> dict:
        """Return full metadata dict for a model."""
        models = self._data.get("models", {})
        if model_name not in models:
            raise KeyError(
                f"Model '{model_name}' not found in MODEL_REGISTRY.json.\n"
                f"Available models: {list(models.keys())}"
            )
        return models[model_name]

    def model_path(self, role: str, weight: str = "pt") -> Path:
        """Return absolute Path to a model weight file by pipeline role.

        Args:
            role:   Pipeline role key (e.g. 'brain_detection_primary').
            weight: Weight format key — 'pt' or 'onnx'.

        Returns:
            Absolute Path to the weight file.
        """
        name = self.active_model_name(role)
        meta = self.info(name)
        rel  = meta["weights"].get(weight)
        if rel is None:
            raise ValueError(
                f"Model '{name}' has no '{weight}' weight registered in MODEL_REGISTRY.json."
            )
        return self._path.parent / rel

    def model_path_for(self, model_name: str, weight: str = "pt") -> Path:
        """Return absolute Path to a specific model by name (bypasses active_models)."""
        meta = self.info(model_name)
        rel  = meta["weights"].get(weight)
        if rel is None:
            raise ValueError(
                f"Model '{model_name}' has no '{weight}' weight registered."
            )
        return self._path.parent / rel

    def candidate_model_path(self, role: str, weight: str = "pt") -> Path:
        """Return a candidate weight while preserving non-active governance."""
        name = self.candidate_model_name(role)
        return self.model_path_for(name, weight)

    def candidate_validation_issues(self, weight: str = "pt") -> list[str]:
        """Validate candidate role references and weights separately from active roles."""
        issues: list[str] = []
        models = self._data.get("models", {})
        for role, name in self._data.get("candidate_models", {}).items():
            model = models.get(name)
            if not model:
                issues.append(f"candidate role {role!r} references unknown model {name!r}")
                continue
            if model.get("lifecycle") != "experimental_candidate_only":
                issues.append(f"candidate model {name!r} lacks experimental_candidate_only lifecycle")
            raw = model.get("weights", {}).get(weight)
            if not raw:
                issues.append(f"candidate model {name!r} has no {weight!r} weight")
                continue
            path = Path(raw)
            resolved = path if path.is_absolute() else self._path.parent / path
            if not resolved.is_file():
                issues.append(f"candidate model {name!r} weight is missing: {resolved}")
        return issues

    def validation_issues(self, *, active_only: bool = True, weight: str = "pt") -> list[str]:
        """Return registry integrity issues without changing registry state."""
        issues: list[str] = []
        names = (
            list(self._data.get("active_models", {}).values())
            if active_only
            else list(self._data.get("models", {}))
        )
        for role, name in self._data.get("active_models", {}).items():
            if name not in self._data.get("models", {}):
                issues.append(f"active role {role!r} references unknown model {name!r}")
        for name in dict.fromkeys(names):
            model = self._data.get("models", {}).get(name)
            if not model:
                continue
            raw = model.get("weights", {}).get(weight)
            if not raw:
                issues.append(f"model {name!r} has no {weight!r} weight")
                continue
            path = Path(raw)
            resolved = path if path.is_absolute() else self._path.parent / path
            if not resolved.is_file():
                issues.append(f"model {name!r} weight is missing: {resolved}")
        return issues

    def validate(self, *, active_only: bool = True, weight: str = "pt") -> None:
        """Raise when a role/model/weight reference is invalid or missing."""
        issues = self.validation_issues(active_only=active_only, weight=weight)
        if issues:
            raise ValueError("Invalid MedAI model registry:\n- " + "\n- ".join(issues))

    def active_info(self, role: str) -> dict:
        """Return metadata for the currently active model of a role."""
        return self.info(self.active_model_name(role))

    def classes(self, role: str) -> list[str]:
        """Return class names for the active model of a role."""
        return self.active_info(role)["classes"]

    def imgsz(self, role: str) -> int:
        """Return recommended imgsz for the active model of a role."""
        return self.active_info(role).get("imgsz", 640)

    # ------------------------------------------------------------------
    # Listing helpers
    # ------------------------------------------------------------------

    def list_models(self) -> list[str]:
        return list(self._data.get("models", {}).keys())

    def list_roles(self) -> list[str]:
        return list(self._data.get("active_models", {}).keys())

    def list_candidate_roles(self) -> list[str]:
        return list(self._data.get("candidate_models", {}).keys())

    def print_summary(self) -> None:
        """Print a human-readable table of active models per role."""
        print("\n=== MedAI Model Registry ===")
        print(f"{'Role':<35} {'Active Model':<30} {'mAP50':>6} {'mAP50-95':>9}")
        print("-" * 85)
        for role, name in self._data.get("active_models", {}).items():
            meta    = self._data["models"].get(name, {})
            metrics = meta.get("metrics", {})
            map50   = metrics.get("mAP50",    "-")
            map9595 = metrics.get("mAP50_95", "-")
            map50_s   = f"{map50:.4f}"   if isinstance(map50,   float) else str(map50)
            map9595_s = f"{map9595:.4f}" if isinstance(map9595, float) else str(map9595)
            print(f"  {role:<33} {name:<30} {map50_s:>6} {map9595_s:>9}")
        print()

    def print_all_models(self) -> None:
        """Print a table of all registered models."""
        print("\n=== All Registered Models ===")
        print(f"{'Model':<35} {'mAP50':>6} {'mAP50-95':>9}  Notes")
        print("-" * 90)
        for name, meta in self._data.get("models", {}).items():
            metrics = meta.get("metrics", {})
            map50   = metrics.get("mAP50",    "-")
            map9595 = metrics.get("mAP50_95", "-")
            map50_s   = f"{map50:.4f}"   if isinstance(map50,   float) else str(map50)
            map9595_s = f"{map9595:.4f}" if isinstance(map9595, float) else str(map9595)
            notes = meta.get("notes", "")[:45]
            print(f"  {name:<33} {map50_s:>6} {map9595_s:>9}  {notes}")
        print()


# Module-level singleton — import and use directly
registry = ModelRegistry()


if __name__ == "__main__":
    registry.print_summary()
    registry.print_all_models()
