"""JakeBrain Versioned Capability Ladder Package (v22..v30, 90 Executable Layers).

Provides side-effect-free dynamic version discovery and lazy engine loading so
individual versions (`v22` through `v30`) can be imported, tested, or promoted
independently and sequentially via `ladder_runner.py`.
"""
from __future__ import annotations

import importlib
import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Dict, List, Optional, Tuple

VERSIONS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = VERSIONS_DIR.parent

EXPECTED_VERSIONS: Tuple[str, ...] = (
    "v22",
    "v23",
    "v24",
    "v25",
    "v26",
    "v27",
    "v28",
    "v29",
    "v30",
)
EXPECTED_LAYERS_PER_VERSION = 10
EXPECTED_TOTAL_LAYERS = len(EXPECTED_VERSIONS) * EXPECTED_LAYERS_PER_VERSION  # 90


def _ensure_skill_root_on_path() -> None:
    root_str = str(SKILL_ROOT)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def load_engine(version: str, versions_dir: Optional[Path] = None) -> ModuleType:
    """Dynamically load `versions.<version>.engine` from disk."""
    ver = version.strip()
    if not ver.startswith("v"):
        ver = f"v{ver}"
    base_dir = Path(versions_dir).resolve() if versions_dir is not None else VERSIONS_DIR
    engine_path = base_dir / ver / "engine.py"
    if not engine_path.is_file():
        raise FileNotFoundError(f"Engine file not found for {ver}: {engine_path}")

    if base_dir == VERSIONS_DIR:
        _ensure_skill_root_on_path()
        return importlib.import_module(f"versions.{ver}.engine")

    mod_name = f"_jakebrain_dyn_{abs(hash(str(engine_path)))}_{ver}_engine"
    spec = importlib.util.spec_from_file_location(mod_name, str(engine_path))
    if spec is None or spec.loader is None:
        raise ImportError(f"Cannot build import spec for {engine_path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = module
    spec.loader.exec_module(module)
    return module


def discover_versions(versions_dir: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Return status metadata for `v22`..`v30` without failing on pending builds."""
    base_dir = Path(versions_dir).resolve() if versions_dir is not None else VERSIONS_DIR
    records: List[Dict[str, Any]] = []
    for ver in EXPECTED_VERSIONS:
        vdir = base_dir / ver
        manifest_path = vdir / "manifest.json"
        engine_path = vdir / "engine.py"
        manifest_data: Optional[Dict[str, Any]] = None
        if manifest_path.is_file():
            try:
                manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception:
                manifest_data = None
        records.append(
            {
                "version": ver,
                "dir_exists": vdir.is_dir(),
                "manifest_exists": manifest_path.is_file(),
                "engine_exists": engine_path.is_file(),
                "ready": manifest_path.is_file() and engine_path.is_file(),
                "title": (manifest_data or {}).get("title"),
            }
        )
    return records


__all__ = [
    "VERSIONS_DIR",
    "SKILL_ROOT",
    "EXPECTED_VERSIONS",
    "EXPECTED_LAYERS_PER_VERSION",
    "EXPECTED_TOTAL_LAYERS",
    "load_engine",
    "discover_versions",
]
