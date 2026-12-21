"""Loads the versioned parameter files (mechanics/params/*.yaml)."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=None)
def load(name: str) -> dict:
    with open(ROOT / "params" / f"{name}.yaml") as f:
        return yaml.safe_load(f)


def k(name: str) -> float:
    """Stiffness of a shared component, N/mm (or N*mm/rad for tilt entries)."""
    e = load("components")["stiffness"][name]["k"]
    return e * 1e3
