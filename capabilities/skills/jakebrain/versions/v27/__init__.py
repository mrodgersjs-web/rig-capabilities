"""JakeBrain v27: Continuous Self-Learning, RLM Trajectory Mining & Skill Evolution (L01..L10)."""
from __future__ import annotations

from .engine import (
    LAYER_SPECS,
    TITLE,
    VERSION,
    run_all_layers,
    run_layer,
    self_test,
)

__all__ = [
    "VERSION",
    "TITLE",
    "LAYER_SPECS",
    "run_layer",
    "run_all_layers",
    "self_test",
]
