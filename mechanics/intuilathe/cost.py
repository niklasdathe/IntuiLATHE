"""Transparent structure cost: material + timed operations + one-time work, per batch size."""
from __future__ import annotations

from dataclasses import dataclass, field

from .params import load


@dataclass
class Op:
    """One operation. setup_min is per batch, run_min per machine (all handling included)."""
    part: str
    feature: str
    process: str            # key of process.yaml rate_eur_per_h
    setup_min: float
    run_min: float
    direction: str = "-"    # approach direction for machining, e.g. "+Y"
    datum: str = "-"
    fixture: str = "-"
    tool: str = "-"
    tolerance: str = "-"
    inspect: str = "-"
    status: str = "required"  # required | removable | awaiting trial


@dataclass
class Cost:
    ops: list = field(default_factory=list)
    material: list = field(default_factory=list)   # (part, key, kg)
    bought: list = field(default_factory=list)     # (what, eur, tag)
    one_time: list = field(default_factory=list)   # (what, eur): programs, fixtures
    coat_m2: float = 0.0

    def op(self, *a, **k):
        self.ops.append(Op(*a, **k))

    def mat(self, part, key, kg):
        self.material.append((part, key, kg))

    def laser(self, part, key, t_mm, area_m2, cut_m, pierces, parts=1, setup_min=8.0, utilisation=0.8, rho=7850):
        """Laser-cut plate: sheet mass at the given nesting utilisation plus cutting time."""
        p = load("process")
        self.mat(part, key, area_m2 * t_mm * 1e-3 * rho / utilisation)
        v = p["laser_m_per_min"][t_mm]
        self.op(part, f"laser cut {t_mm} mm", "laser", setup_min, cut_m / v + pierces * p["pierce_s"] / 60 + 0.3 * parts)

    def bends(self, part, n, setup_min=12.0):
        self.op(part, f"{n} bends", "brake", setup_min, n * load("process")["bend_min"])

    def weld(self, part, metres, fit_min, setup_min=20.0):
        self.op(part, f"weld {metres:.2f} m", "weld", setup_min, metres / load("process")["weld_m_per_min"] + fit_min)

    def breakdown(self, n: int) -> dict:
        p = load("process")
        r, mk = p["rate_eur_per_h"], p["material_eur_per_kg"]
        # small lots buy material at retail
        fm = {1: 1.8, 10: 1.25}.get(n, 1.0) if n < 100 else (0.92 if n >= 1000 else 1.0)
        out = {
            "material": fm * sum(kg * mk[key] for _, key, kg in self.material),
            "coating": self.coat_m2 * p["powder_coat_eur_per_m2"] * (2.0 if n == 1 else 1.0),
            "bought": fm * sum(e for _, e, _ in self.bought),
            "one-time": sum(e for _, e in self.one_time) / n,
        }
        for o in self.ops:
            key = {"laser": "cutting", "brake": "forming", "weld": "welding", "assembly": "assembly", "cast": "casting",
                   "inspect": "inspection"}.get(o.process, "machining")
            out[key] = out.get(key, 0.0) + (o.setup_min / n + o.run_min) / 60 * r[o.process]
        out["overhead"] = (p["overhead"] - 1) * sum(out.values())
        return out

    def total(self, n: int) -> float:
        return sum(self.breakdown(n).values())

    def sides(self) -> int:
        """Distinct part + direction pairs that need machining."""
        return len({(o.part, o.direction) for o in self.ops if o.process.startswith(("mill", "grind"))})

    def setups(self) -> int:
        return sum(1 for o in self.ops if o.process.startswith(("mill", "grind")))
