"""Figure 1 data: input-output sources live from nxbase + literature from SM2.

Figure 1 (Citterio et al. 2026) is a per-technology box plot of physical
electricity emission factors. This blogpost version pools:

* **nxbase, live** — the input-output / supply-use sources, per country x
  technology (physical life-cycle footprint, tCO2eq/TJ -> gCO2eq/kWh via the
  activity footprint ``fa``, aggregated with gwp): **nxsut 3.0** and **EX3h**
  (EXIOBASE Hybrid). Their per-country spread is the box's richness.
* **EMERGING-E was tried and dropped.** Its power-disaggregated *monetary*
  footprints, converted with a 2018-deflated **aggregate** electricity price,
  give physically impossible per-technology results (hydro/wind/solar ~700-900
  gCO2eq/kWh vs the real <50) — an aggregate price cannot be applied per
  technology. So it is excluded, not shown with an asterisk.
* **the article's SM2, build-time** — the literature distribution that does not
  fit nxbase's one-value-per-key model: **Ecoinvent** (Steubing et al.),
  **Electricity Maps**, **IPCC**, **NREL**. (SM2's own "EXIO Hybrid" is dropped
  in favour of the live EX3h above.)

Run: ``python blogpost/query_figure1.py`` -> ``blogpost/data/figure1.json``.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from openpyxl import load_workbook
from nxbase.client import gwp, query
from nxbase.units import convert_unit

HERE = Path(__file__).resolve().parent
SM2 = HERE.parent / "Citterio_JIE_2026_SM2.xlsx"
API_URL = os.environ.get("NXBASE_API_URL", "http://127.0.0.1:8000")

CLEAN = {"Nuclear", "Hydro", "Wind", "Solar", "Geothermal", "Biomass and waste", "Tide and wave"}
_UT = {"tCO2eq": "mass-equivalent", "gCO2eq": "mass-equivalent", "TJ": "energy", "kWh": "energy",
       "MtCO2eq": "mass-equivalent", "MEUR": "currency", "EUR": "currency", "USD": "currency", "MUSD": "currency"}

# ---- SM2 literature (build-time, raw distribution) ----
SM2_SOURCES = {  # SM2 "Source" -> chart label
    "Ecoinvent": "Ecoinvent", "Electricity Maps": "Electricity Maps", "IPCC": "IPCC", "NREL": "NREL",
}  # "EXIO Hybrid" intentionally excluded (use live EX3h instead)
SHEETS = {"direct": "DCI by technology", "lifecycle": "LCCI by technology"}

# ---- nxbase IO: activity ("Power production - X") -> aggregated technology ----
ACT_AGGR = {
    "Coal": "Coal", "Natural gas": "Natural Gas", "Hydro": "Hydro", "Nuclear": "Nuclear",
    "Solar": "Solar", "Solar photovoltaic": "Solar", "Solar thermal": "Solar", "Wind": "Wind",
    "Biomass and waste": "Biomass and waste", "Geothermal": "Geothermal", "Oil products": "Oil",
    "Other renewables": "Geothermal", "Not classified": "Oil",
}
# "Nec" (not elsewhere classified, thermal catch-all) is folded into Oil.
AGGR_REMAP = {"Nec": "Oil"}


def _sm2_records():
    wb = load_workbook(SM2, read_only=True, data_only=True)
    out = []
    for flow, sheet in SHEETS.items():
        ws = wb[sheet]
        it = ws.iter_rows(values_only=True)
        idx = {str(h).strip(): i for i, h in enumerate(next(it)) if h}
        for r in it:
            val, aggr, src = r[idx["GWP100"]], r[idx["Technology_aggr"]], r[idx["Source"]]
            if val is None or aggr is None or src not in SM2_SOURCES:
                continue
            v = float(val) * (1000.0 if r[idx["Unit"]] == "kg/kWh" else 1.0)
            aggr = AGGR_REMAP.get(str(aggr).strip(), str(aggr).strip())
            out.append({"flow": flow, "tech": aggr, "source": SM2_SOURCES[src],
                        "value": round(v, 2), "clean": aggr in CLEAN, "approx": False})
    return out


# nxbase gwp parameter -> chart flow. Footprint = life-cycle (fa, through the
# model); Intensity = direct (ea, activity-side direct coefficients, biogenic
# CO2 carried at GWP factor 0 so combustion of biomass reads ~0, IPCC-style).
_PARAM_FLOW = {"Footprint": "lifecycle", "Intensity": "direct"}


def _io_records(api_url, source_short, label):
    """nxbase IO per-country per-technology emissions -> gCO2eq/kWh, both flows:
    Footprint -> life-cycle, Intensity -> direct (one gwp call returns both)."""
    df = gwp(api_url, scheme="GHG.AR5.Y100", source=source_short)
    df = df[df["activity"].astype(str).str.startswith("Power production - ")]
    out = []
    for _, r in df.iterrows():
        flow = _PARAM_FLOW.get(str(r["parameter"]))
        if not flow:
            continue
        aggr = ACT_AGGR.get(str(r["activity"]).replace("Power production - ", ""))
        if not aggr:
            continue
        hit = convert_unit(r["unit"], {"mass-equivalent": "gCO2eq", "energy": "kWh"}, _UT)
        if not hit:
            continue
        out.append({"flow": flow, "tech": aggr, "source": label,
                    "value": round(float(r["value"]) * hit[0], 1), "clean": aggr in CLEAN, "approx": False})
    return out


def build(api_url=API_URL):
    records = _sm2_records()
    records += _io_records(api_url, "NXS30.GHG.Y23", "nxsut 3.0")
    records += _io_records(api_url, "EX3318h.GHG", "EXIOBASE Hybrid")
    techs = sorted({r["tech"] for r in records})
    return {"records": records, "technologies": techs,
            "clean": sorted(t for t in techs if t in CLEAN)}


def main():
    data = build()
    out = HERE / "data" / "figure1.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    print(f"wrote {len(data['records'])} datapoints, {len(data['technologies'])} technologies -> {out}")
    import collections
    for flow in ("direct", "lifecycle"):
        by = collections.Counter(r["source"] for r in data["records"] if r["flow"] == flow)
        print(f"  {flow:9}: {dict(by)}")


if __name__ == "__main__":
    main()
