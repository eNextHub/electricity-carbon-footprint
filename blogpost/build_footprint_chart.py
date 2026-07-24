"""Bake blogpost/data/footprint_2017.json into the self-contained chart HTML.

Reproducible pipeline: ``query_nxbase.py`` (anonymous nxbase query -> JSON) then
this (JSON + template -> a self-contained HTML fragment with the data inlined,
embeddable in the Hugo post or viewable standalone).

    python blogpost/query_nxbase.py
    python blogpost/build_footprint_chart.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    data = json.loads((HERE / "data" / "footprint_2017.json").read_text())
    template = (HERE / "charts" / "footprint_spread_2017.template.html").read_text()
    html = template.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = HERE / "charts" / "footprint_spread_2017.html"
    out.write_text(html)
    print(f"baked {len(data)} countries -> {out} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
