"""Pull the blogpost's chart data from nxbase — anonymously, open tier only.

The eNextGen blogpost reproduces the paper's Figure 2 from **anonymous** queries
against the nxbase open API (no token, ``source.visibility='open'`` only). This
module is the single data-access point: it uses the official ``nxbase`` client
with ``token=None`` (anonymous) and shapes the result exactly as Figure 2 needs.

Figure 2 crosses two source-type dimensions (Citterio et al., JIE 2026):
  * **flow**: direct (nxbase parameter ``Intensity``) vs life-cycle (``Footprint``)
  * **type**: monetary (input-output) vs physical (LCA / measured)
and two years (2017, 2023). Marker shape = source, colour = type.

Two kinds of source:
  * elaborated g/kWh sources served directly (SOURCES);
  * native **monetary** IO sources (EMERGING/EORA/GLORIA), fetched in native
    units (kgCO2eq/MEUR, MtCO2eq/MUSD, …) and converted to gCO2eq/kWh here with
    nxbase's own price context + governed ECB.FX (the same engine the API uses).

Run it to (re)generate ``blogpost/data/figure2.json``:

    python blogpost/query_nxbase.py            # localhost dev API
    NXBASE_API_URL=https://<hosted> python blogpost/query_nxbase.py
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from nxbase.client import query  # official client; token=None -> anonymous
from nxbase.units import convert_unit

API_URL = os.environ.get("NXBASE_API_URL", "http://127.0.0.1:8000")

# Elaborated sources already in gCO2eq/kWh. label -> (nxbase name, type, {flow: parameter}).
SOURCES: dict[str, tuple[str, str, dict[str, str]]] = {
    "GTAP": ("GTAP 11 Power — electricity GHG EF (Citterio elaborated)", "Monetary",
             {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EXIOBASE ixi": ("EXIOBASE Monetary 3.10.2 ixi — electricity GHG EF (Citterio elaborated)", "Monetary",
                     {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EXIOBASE pxp": ("EXIOBASE Monetary 3.10.2 pxp — electricity GHG EF (Citterio elaborated)", "Monetary",
                     {"direct": "Intensity", "lifecycle": "Footprint"}),
    "NREL": ("NREL LCA — electricity GHG footprint (Citterio elaborated)", "Physical", {"lifecycle": "Footprint"}),
    "IPCC": ("IPCC — electricity GHG footprint (Citterio elaborated)", "Physical", {"lifecycle": "Footprint"}),
    "JRC": ("JRC — electricity GHG footprint (Citterio elaborated)", "Physical",
            {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EMBER": ("EMBER Yearly Electricity Data (CO2 intensity) 2025", "Physical", {"lifecycle": "Intensity"}),
    "Egrid": ("eGRID — US electricity GHG intensity (Citterio elaborated)", "Physical", {"direct": "Intensity"}),
    "Electricity Maps": ("Electricity Maps — electricity GHG EF (Citterio elaborated)", "Physical",
              {"direct": "Intensity", "lifecycle": "Footprint"}),
    "EORA": ("Eora26 — electricity GHG EF (Citterio elaborated)", "Monetary",
             {"direct": "Intensity", "lifecycle": "Footprint"}),
    "GLORIA": ("GLORIA — electricity GHG footprint (Citterio elaborated)", "Monetary",
               {"lifecycle": "Footprint"}),
}

# Open EMERGING, ingested via from_mario (open, CC BY 4.0): native monetary
# footprint by CO2-by-fuel satellite (MtCO2eq/MUSD). Per country we sum the 7
# fuel rows to a CO2 total, then convert to gCO2eq/kWh via the price context +
# ECB.FX — the same engine as the API. label -> {source short: year}.
EMERGING_OPEN: dict[int, str] = {2017: "EMERGING 2017", 2023: "EMERGING 2023"}
EMERGING_PARAM_FLOW = {"Intensity": "direct", "Footprint": "lifecycle"}

YEARS = [2017, 2023]
EXCLUDE = {"Cyprus", "Luxembourg", "Malta"}  # CY, LU, MT — dropped in the paper

# unit_types for the local conversion (matches the governed `unit` table).
# Every unit that can appear in a source or target must be classified here, or
# convert_unit can't retarget it (e.g. a missing "TJ" left nxsut's /TJ
# denominator unconverted -> values 1e6x too large).
_UT = {
    "kgCO2eq": "mass-equivalent", "gCO2eq": "mass-equivalent", "tCO2eq": "mass-equivalent",
    "ktCO2eq": "mass-equivalent", "MtCO2eq": "mass-equivalent",
    "MEUR": "currency", "EUR": "currency", "USD": "currency", "MUSD": "currency", "kUSD": "currency",
    "kWh": "energy", "MWh": "energy", "GWh": "energy", "TWh": "energy",
    "J": "energy", "kJ": "energy", "MJ": "energy", "GJ": "energy", "TJ": "energy", "PJ": "energy",
}

ISO2 = {
    "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG", "Croatia": "HR",
    "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE", "Finland": "FI",
    "France": "FR", "Germany": "DE", "Greece": "GR", "Hungary": "HU",
    "Ireland": "IE", "Italy": "IT", "Latvia": "LV", "Lithuania": "LT",
    "Netherlands": "NL", "Poland": "PL", "Portugal": "PT", "Romania": "RO",
    "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES", "Sweden": "SE",
    "United States": "US",
}


def _prices_and_fx(api_url: str):
    """Governed electricity prices {(site, year): (value, unit)} and USD-per-EUR
    ECB rates {year: rate} — for converting native monetary IO to gCO2eq/kWh."""
    prices = {}
    pdf = query(api_url, parameter="Price")
    for _, r in pdf.iterrows():
        prices[(r["site"], int(r["period"]))] = (float(r["value"]), r["unit"])
    usdeur = {}
    fdf = query(api_url, parameter="Exchange rate")
    for _, r in fdf.iterrows():
        q = str(r.get("flow_quote") or r.get("flow") or "")
        if "US dollar" in q or q.startswith("US"):
            per = r.get("period")
            if per is not None:
                usdeur[int(per)] = float(r["value"])
    return prices, usdeur


def _to_gkwh(value, unit, site, year, prices, usdeur):
    """native monetary value -> gCO2eq/kWh via the price context (+ ECB.FX for
    US$-denominated units), using the same convert_unit engine as the API."""
    if (site, year) not in prices:
        return None
    pval, punit = prices[(site, year)]  # (0.067, "EUR/kWh")
    contexts = [(pval, punit, "price")]
    if "USD" in unit and year in usdeur:  # EUR/kWh -> USD/kWh via governed ECB.FX
        contexts.append((pval * usdeur[year], "USD/kWh", "price via FX"))
    hit = convert_unit(unit, {"currency": "kWh", "mass-equivalent": "gCO2eq"}, _UT, contexts=contexts)
    return round(value * hit[0], 1) if hit else None


def _emerging_open(api_url, prices, usdeur):
    """Open EMERGING (from_mario): per country, sum the 7 CO2-by-fuel rows to a
    total and convert MtCO2eq/MUSD -> gCO2eq/kWh. Returns Figure-2 records."""
    recs: list[dict] = []
    got = False
    for yr, short in EMERGING_OPEN.items():
        df = query(api_url, source=short)  # anonymous; open tier
        if df.empty:
            continue
        for param, flow in EMERGING_PARAM_FLOW.items():
            sub = df[df["parameter"] == param]
            if sub.empty:
                continue
            totals = sub.groupby("site")["value"].sum()   # sum over the 7 fuels
            units = sub.groupby("site")["unit"].first()
            for site, total in totals.items():
                if site not in ISO2 or site in EXCLUDE:
                    continue
                val = _to_gkwh(float(total), units[site], site, yr, prices, usdeur)
                if val is None:
                    continue
                recs.append({"country": site, "iso": ISO2[site], "source": "EMERGING",
                             "type": "Monetary", "flow": flow, "year": yr, "value": round(val, 1)})
                got = True
    return recs, got


def fetch_figure2(api_url: str = API_URL) -> dict:
    """Every (source, flow, year, country) point for Figure 2 (see module doc)."""
    # index Footprint/Intensity once: (source, parameter, site, year) -> (value, unit)
    idx: dict[tuple, tuple[float, str]] = {}
    for parameter in ("Footprint", "Intensity"):
        df = query(api_url, parameter=parameter)  # token=None (anonymous)
        for _, r in df.iterrows():
            try:
                yr = int(r["period"])
            except (TypeError, ValueError):
                continue
            idx[(r["source"], parameter, r["site"], yr)] = (float(r["value"]), r["unit"])

    prices, usdeur = _prices_and_fx(api_url)
    records: list[dict] = []
    present: list[dict] = []

    def emit(config, convert):
        for label, (nxname, stype, flows) in config.items():
            got = False
            for flow, parameter in flows.items():
                for yr in YEARS:
                    for country in ISO2:
                        if country in EXCLUDE:
                            continue
                        vu = idx.get((nxname, parameter, country, yr))
                        if vu is None:
                            continue
                        value, unit = vu
                        if convert:
                            value = _to_gkwh(value, unit, country, yr, prices, usdeur)
                            if value is None:
                                continue
                        records.append({
                            "country": country, "iso": ISO2[country], "source": label,
                            "type": stype, "flow": flow, "year": yr, "value": round(value, 1),
                        })
                        got = True
            if got:
                present.append({"label": label, "type": stype})

    emit(SOURCES, convert=False)

    # Open EMERGING (from_mario), converted from native monetary here.
    em_recs, em_got = _emerging_open(api_url, prices, usdeur)
    if em_got:
        records.extend(em_recs)
        present.append({"label": "EMERGING", "type": "Monetary"})

    # nxsut 3.0 — eNextGen's open supply-use table. Its electricity **need**
    # footprint is a by-substance GHG account, so aggregate to CO2eq (gwp) and
    # convert tCO2eq/TJ -> gCO2eq/kWh (same-dimension). 2017 and 2023. (Physical,
    # life-cycle; the open successor of the paper's EXIOBASE-hybrid.)
    from nxbase.client import gwp
    nxs = []
    for src, yr in (("NXS30.GHG.Y17", 2017), ("NXS30.GHG.Y23", 2023)):
        gdf = gwp(api_url, scheme="GHG.AR5.Y100", source=src, commodity="Electricity need")
        for _, r in gdf.iterrows():
            site = r["site"]
            if site not in ISO2 or site in EXCLUDE:
                continue
            hit = convert_unit(r["unit"], {"mass-equivalent": "gCO2eq", "energy": "kWh"}, _UT)
            if not hit:
                continue
            nxs.append({
                "country": site, "iso": ISO2[site], "source": "nxsut 3.0",
                "type": "Physical", "flow": "lifecycle", "year": yr,
                "value": round(float(r["value"]) * hit[0], 1),
            })
    if nxs:
        records.extend(nxs)
        present.append({"label": "nxsut 3.0", "type": "Physical"})

    return {"records": records, "sources": present}


def main() -> None:
    data = fetch_figure2()
    out = Path(__file__).resolve().parent / "data" / "figure2.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    combos = sorted({(r["flow"], r["year"]) for r in data["records"]})
    print(f"wrote {len(data['records'])} records, {len(data['sources'])} sources -> {out}")
    for flow, yr in combos:
        rs = [r for r in data["records"] if r["flow"] == flow and r["year"] == yr]
        srcs = sorted({r["source"] for r in rs})
        print(f"  {flow:9} {yr}: {len(rs):3} pts, sources: {', '.join(srcs)}")


if __name__ == "__main__":
    main()
