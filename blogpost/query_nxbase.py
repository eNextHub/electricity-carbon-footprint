"""Pull the blogpost's chart data from nxbase — anonymously, open tier only.

The eNextGen blogpost reproduces the paper's Figure 2 from **anonymous** queries
against the nxbase open API (no token, ``source.visibility='open'`` only). This
module is the single data-access point: it uses the official ``nxbase`` client
with ``token=None`` (anonymous) and shapes the result exactly as Figure 2 needs.

Figure 2 crosses two source-type dimensions (Citterio et al., JIE 2026):
  * **flow**: direct (nxbase parameter ``Intensity``) vs life-cycle (``Footprint``)
  * **type**: monetary (input-output) vs physical (LCA / measured)
and two years (2017, 2023). Marker shape = source, colour = type.

Run it to (re)generate ``blogpost/data/figure2.json``:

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

# Source config, matching the paper's physical_efs typology. Each entry:
#   label -> (nxbase source name, type, {flow: nxbase parameter that carries it})
# flow is the Figure-2 axis: "direct" | "lifecycle". The nxbase parameter is
# usually Intensity->direct / Footprint->lifecycle; the exception is EMBER,
# which the paper places in the life-cycle panels though nxbase stores its value
# under Intensity (EMBER's operational CO2 intensity) — we follow the paper.
SOURCES: dict[str, tuple[str, str, dict[str, str]]] = {
    "GTAP": ("GTAP 11 Power — electricity GHG EF (Citterio elaborated)", "Monetary",
             {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EXIOBASE ixi": ("EXIOBASE Monetary 3.10.2 ixi — electricity GHG EF (Citterio elaborated)", "Monetary",
                     {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EXIOBASE pxp": ("EXIOBASE Monetary 3.10.2 pxp — electricity GHG EF (Citterio elaborated)", "Monetary",
                     {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EMERGING": ("EMERGING — electricity GHG EF (Citterio elaborated)", "Monetary",
                 {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EORA": ("Eora26 — electricity GHG EF (Citterio elaborated)", "Monetary",
             {"direct": "Intensity", "lifecycle": "Footprint"}),
    "GLORIA": ("GLORIA — electricity GHG footprint (Citterio elaborated)", "Monetary",
               {"lifecycle": "Footprint"}),
    "NREL": ("NREL LCA — electricity GHG footprint (Citterio elaborated)", "Physical",
             {"lifecycle": "Footprint"}),
    "IPCC": ("IPCC — electricity GHG footprint (Citterio elaborated)", "Physical",
             {"lifecycle": "Footprint"}),
    "JRC": ("JRC — electricity GHG footprint (Citterio elaborated)", "Physical",
            {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EMBER": ("EMBER Yearly Electricity Data (CO2 intensity) 2025", "Physical",
              {"lifecycle": "Intensity"}),  # paper: life-cycle panel; nxbase param Intensity
    "Egrid": ("eGRID — US electricity GHG intensity (Citterio elaborated)", "Physical",
              {"direct": "Intensity"}),
}

YEARS = [2017, 2023]
EXCLUDE = {"Cyprus", "Luxembourg", "Malta"}  # CY, LU, MT — dropped in the paper

ISO2 = {
    "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Croatia": "HR",
    "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE", "Finland": "FI",
    "France": "FR", "Germany": "DE", "Greece": "GR", "Hungary": "HU",
    "Ireland": "IE", "Italy": "IT", "Latvia": "LV", "Lithuania": "LT",
    "Netherlands": "NL", "Poland": "PL", "Portugal": "PT", "Romania": "RO",
    "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES", "Sweden": "SE",
    "United States": "US",
}


def fetch_figure2(api_url: str = API_URL) -> dict:
    """Anonymously fetch every (source, flow, year, country) point for Figure 2.

    Returns ``{"records": [...], "sources": [...]}`` where each record is
    ``{country, iso, source, type, flow, year, value}`` (value gCO2eq/kWh; EMBER
    is operational CO2, g/kWh) and ``sources`` lists the source metadata
    (label, type) in a stable order for the legend. Only nxbase ``open`` sources
    that actually returned rows appear.
    """
    # Query each nxbase parameter once, over both years; index by
    # (source name, parameter, country, year) -> value.
    idx: dict[tuple, float] = {}
    for parameter in ("Footprint", "Intensity"):
        df = query(api_url, parameter=parameter)  # token=None (anonymous)
        if df.empty:
            continue
        for _, r in df.iterrows():
            try:
                yr = int(r["period"])
            except (TypeError, ValueError):
                continue
            idx[(r["source"], parameter, r["site"], yr)] = float(r["value"])

    records: list[dict] = []
    present: list[dict] = []
    for label, (nxname, stype, flows) in SOURCES.items():
        got_any = False
        for flow, parameter in flows.items():
            for yr in YEARS:
                for country in ISO2:
                    if country in EXCLUDE:
                        continue
                    v = idx.get((nxname, parameter, country, yr))
                    if v is None:
                        continue
                    records.append({
                        "country": country, "iso": ISO2[country], "source": label,
                        "type": stype, "flow": flow, "year": yr, "value": round(v, 1),
                    })
                    got_any = True
        if got_any:
            present.append({"label": label, "type": stype})

    return {"records": records, "sources": present}


def main() -> None:
    data = fetch_figure2()
    out = Path(__file__).resolve().parent / "data" / "figure2.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    n = len(data["records"])
    combos = sorted({(r["flow"], r["year"]) for r in data["records"]})
    print(f"wrote {n} records, {len(data['sources'])} sources -> {out}")
    for flow, yr in combos:
        rs = [r for r in data["records"] if r["flow"] == flow and r["year"] == yr]
        srcs = sorted({r["source"] for r in rs})
        print(f"  {flow:9} {yr}: {len(rs):3} pts, sources: {', '.join(srcs)}")


if __name__ == "__main__":
    main()
