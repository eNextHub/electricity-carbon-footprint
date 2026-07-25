"""Bake blogpost/data/figure1.json into the self-contained Figure-1 chart HTML.

    python blogpost/figure1_data.py     # SM2 -> figure1.json
    python blogpost/build_figure1.py    # JSON + template -> figure1.html
"""
from __future__ import annotations
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main() -> None:
    data = json.loads((HERE / "data" / "figure1.json").read_text())
    template = (HERE / "charts" / "figure1.template.html").read_text()
    html = template.replace("__DATA__", json.dumps(data, ensure_ascii=False))
    out = HERE / "charts" / "figure1.html"
    out.write_text(html)
    print(f"baked {len(data['records'])} datapoints -> {out} ({len(html)} bytes)")


if __name__ == "__main__":
    main()
