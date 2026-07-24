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

# The four elaborated per-country footprint sources (2017), by family.
# GTAP is the monetary input-output source; NREL/IPCC/JRC are life-cycle.
SOURCES = {
    "GTAP 11 Power — electricity GHG EF (Citterio elaborated)": ("GTAP", "IO"),
    "NREL LCA — electricity GHG footprint (Citterio elaborated)": ("NREL", "LCA"),
    "IPCC — electricity GHG footprint (Citterio elaborated)": ("IPCC", "LCA"),
    "JRC — electricity GHG footprint (Citterio elaborated)": ("JRC", "LCA"),
}

# ISO2 for the chart labels (site names as returned by the API).
ISO2 = {
    "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Croatia": "HR",
    "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE", "Finland": "FI",
    "France": "FR", "Germany": "DE", "Greece": "GR", "Hungary": "HU",
    "Ireland": "IE", "Italy": "IT", "Latvia": "LV", "Lithuania": "LT",
    "Netherlands": "NL", "Poland": "PL", "Portugal": "PT", "Romania": "RO",
    "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES", "Sweden": "SE",
}


def fetch_footprint_2017(api_url: str = API_URL) -> list[dict]:
    """Anonymously fetch the 2017 electricity GHG footprint, one row per country.

    Returns a list of dicts (one per country that has all four sources), each
    ``{country, iso, GTAP, NREL, IPCC, JRC, mean, min, max}``, sorted by mean
    descending. Values are gCO2eq/kWh.
    """
    df = query(api_url, parameter="Footprint", period="2017")  # token=None (anon)
    df = df[df["source"].isin(SOURCES)].copy()
    df["src"] = df["source"].map(lambda s: SOURCES[s][0])

    per_country: dict[str, dict] = {}
    for country, sub in df.groupby("site"):
        vals = {r["src"]: round(float(r["value"]), 1) for _, r in sub.iterrows()}
        if len(vals) < len(SOURCES):  # keep only countries with all four
            continue
        series = list(vals.values())
        per_country[country] = {
            "country": country,
            "iso": ISO2.get(country, country),
            **vals,
            "mean": round(sum(series) / len(series), 1),
            "min": round(min(series), 1),
            "max": round(max(series), 1),
        }

    return sorted(per_country.values(), key=lambda d: d["mean"], reverse=True)


def main() -> None:
    rows = fetch_footprint_2017()
    out = Path(__file__).resolve().parent / "data" / "footprint_2017.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=2))
    print(f"wrote {len(rows)} countries -> {out}")


if __name__ == "__main__":
    main()
