"""JakeBrain v24: Autonomous DAG Planning, Resource Economics & Simulation Engine."""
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
