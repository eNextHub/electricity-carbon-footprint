"""Bake blogpost/data/figure2.json into the self-contained Figure-2 chart HTML.

Reproducible pipeline: query_nxbase.py (anonymous nxbase query -> figure2.json)
then this (JSON + template -> a self-contained HTML fragment, embeddable in the
Hugo post or viewable standalone).

    python blogpost/query_nxbase.py
    python blogpost/build_figure2.py
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    data = json.loads((HERE / "data" / "figure2.json").read_text())
    template = (HERE / "charts" / "figure2.template.html").read_text()
    html = template.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = HERE / "charts" / "figure2.html"
    out.write_text(html)
    print(f"baked {len(data['records'])} records -> {out} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
