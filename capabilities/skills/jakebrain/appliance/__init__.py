"""JakeBrain v30 Dedicated Appliance — Core Cognitive Engine Package.

Pure Python 3.9+ stdlib package exposing:
- ExemplarCortex: SQLite WAL + FTS5 + 768-dim Nomic hybrid worked-exemplar store
- BrainOrgansEngine: 12 computational brain organs + L0-L4 multi-scale reasoning router
"""
from __future__ import annotations

from appliance.exemplar_cortex import (
    DEFAULT_EMBED_FALLBACK_URL,
    DEFAULT_EMBED_MODEL,
    DEFAULT_EMBED_PRIMARY_URL,
    DEFAULT_EXEMPLARS,
    EMBED_DIMS,
    ExemplarCortex,
    hash_trigram_fallback_vector,
)
from appliance.organs_and_router import (
    BrainOrgansEngine,
    LEVEL_TO_MODEL,
    MODEL_TO_LEVEL,
    load_brain_spec,
    sanitize_co_founder_voice,
)

__version__ = "30.1.0"

__all__ = [
    "__version__",
    "BrainOrgansEngine",
    "DEFAULT_EMBED_FALLBACK_URL",
    "DEFAULT_EMBED_MODEL",
    "DEFAULT_EMBED_PRIMARY_URL",
    "DEFAULT_EXEMPLARS",
    "EMBED_DIMS",
    "ExemplarCortex",
    "LEVEL_TO_MODEL",
    "MODEL_TO_LEVEL",
    "hash_trigram_fallback_vector",
    "load_brain_spec",
    "sanitize_co_founder_voice",
]
