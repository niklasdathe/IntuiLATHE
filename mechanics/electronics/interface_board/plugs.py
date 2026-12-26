"""Write docs/interface-board-plugs.md from design.py."""
from pathlib import Path

import design as D

if __name__ == "__main__":
    (Path(__file__).resolve().parents[2] / "docs" / "interface-board-plugs.md").write_text(D.plugs(), encoding="utf8")
