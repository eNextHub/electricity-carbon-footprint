"""Pull the blogpost's chart data from nxbase — anonymously, open tier only.

The eNextGen blogpost reproduces its figures from **anonymous** queries against
the nxbase open API (no token, ``source.visibility='open'`` only). This module is
the single data-access point: it uses the official ``nxbase`` client with
``token=None`` (anonymous) and shapes the result for the charts.

Run it to (re)generate ``blogpost/data/footprint_2017.json``:

    python blogpost/query_nxbase.py            # localhost dev API
    NXBASE_API_URL=https://<hosted> python blogpost/query_nxbase.py

Requires the ``nxbase`` client (``pip install nxbase``) and a reachable open API.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from nxbase.client import query  # official client; token=None -> anonymous

API_URL = os.environ.get("NXBASE_API_URL", "http://127.0.0.1:8000")

# The 2017 electricity-EF sources, grouped by methodological family:
#   IO   = economic input-output models (supply-chain footprint)
#   LCA  = life-cycle inventories (supply-chain footprint)
#   OPER = operational grid emission rate (direct, no upstream)
# Each entry: source name (as the API returns it) -> (label, family, parameter).
SOURCES = {
    "GTAP 11 Power — electricity GHG EF (Citterio elaborated)": ("GTAP", "IO", "Footprint"),
    "EXIOBASE Monetary 3.10.2 ixi — electricity GHG EF (Citterio elaborated)": ("EXIOBASE ixi", "IO", "Footprint"),
    "EXIOBASE Monetary 3.10.2 pxp — electricity GHG EF (Citterio elaborated)": ("EXIOBASE pxp", "IO", "Footprint"),
    "NREL LCA — electricity GHG footprint (Citterio elaborated)": ("NREL", "LCA", "Footprint"),
    "IPCC — electricity GHG footprint (Citterio elaborated)": ("IPCC", "LCA", "Footprint"),
    "JRC — electricity GHG footprint (Citterio elaborated)": ("JRC", "LCA", "Footprint"),
    "EMBER Yearly Electricity Data (CO2 intensity) 2025": ("EMBER", "OPER", "Intensity"),
}
# A country must have these before it is charted (keeps the panel comparable).
REQUIRED = {"GTAP", "EXIOBASE ixi", "EXIOBASE pxp", "NREL", "IPCC", "JRC"}

ISO2 = {
    "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Croatia": "HR",
    "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE", "Finland": "FI",
    "France": "FR", "Germany": "DE", "Greece": "GR", "Hungary": "HU",
    "Ireland": "IE", "Italy": "IT", "Latvia": "LV", "Lithuania": "LT",
    "Netherlands": "NL", "Poland": "PL", "Portugal": "PT", "Romania": "RO",
    "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES", "Sweden": "SE",
}


def fetch_footprint_2017(api_url: str = API_URL) -> list[dict]:
    """Anonymously fetch the 2017 electricity GHG estimate, one row per country.

    Returns a list of dicts (countries that carry every REQUIRED source), each
    ``{country, iso, sources:[{name, family, value}], mean, min, max}`` sorted by
    mean descending. Values are gCO2eq/kWh (EMBER is operational CO2, g/kWh).
    """
    # One query per parameter present in SOURCES, then keep only our sources.
    params = sorted({p for _, _, p in SOURCES.values()})
    frames = [query(api_url, parameter=p, period="2017") for p in params]  # token=None
    import pandas as pd
    df = pd.concat(frames, ignore_index=True)
    # Keep each source only under its designated parameter — several sources
    # carry both Footprint and Intensity, and we want exactly one per source.
    keep = df.apply(
        lambda r: r["source"] in SOURCES and r["parameter"] == SOURCES[r["source"]][2],
        axis=1,
    )
    df = df[keep].copy()
    df["label"] = df["source"].map(lambda s: SOURCES[s][0])
    df["family"] = df["source"].map(lambda s: SOURCES[s][1])

    out: list[dict] = []
    for country, sub in df.groupby("site"):
        srcs = [
            {"name": r["label"], "family": r["family"], "value": round(float(r["value"]), 1)}
            for _, r in sub.iterrows()
        ]
        names = {s["name"] for s in srcs}
        if not REQUIRED.issubset(names):
            continue
        vals = [s["value"] for s in srcs]
        srcs.sort(key=lambda s: (["IO", "LCA", "OPER"].index(s["family"]), s["name"]))
        out.append({
            "country": country,
            "iso": ISO2.get(country, country),
            "sources": srcs,
            "mean": round(sum(vals) / len(vals), 1),
            "min": round(min(vals), 1),
            "max": round(max(vals), 1),
        })

    return sorted(out, key=lambda d: d["mean"], reverse=True)


def main() -> None:
    rows = fetch_footprint_2017()
    out = Path(__file__).resolve().parent / "data" / "footprint_2017.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    n_src = len({s["name"] for d in rows for s in d["sources"]})
    print(f"wrote {len(rows)} countries, {n_src} sources -> {out}")


if __name__ == "__main__":
    main()
