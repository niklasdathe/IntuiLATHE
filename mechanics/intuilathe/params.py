"""Loads the versioned parameter files (mechanics/params/*.yaml)."""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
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


def _merge(dst: dict, src: dict):
    for key, v in src.items():
        if isinstance(v, dict) and isinstance(dst.get(key), dict):
            _merge(dst[key], v)
        else:
            dst[key] = v


@contextmanager
def using(overrides: dict):
    """Replaces entries of components.yaml inside the block, e.g. a design's own turret."""
    c = load("components")
    keep = deepcopy(c)
    _merge(c, overrides)
    try:
        yield c
    finally:
        c.clear()
        c.update(keep)
