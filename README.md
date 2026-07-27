# Electricity carbon footprint

This repository accompanies the article "Carbon intensity of electricity: a
systematic methodological and quantitative review", published (open access) in
the Journal of Industrial Ecology:

> Citterio, C., Golinucci, N., Rinaldi, L. et al. (2026). Carbon intensity of
> electricity: a systematic methodological and quantitative review. *Journal of
> Industrial Ecology.* <https://doi.org/10.1007/s44498-026-00148-3>

It collects the workflow used to calculate and compare electricity carbon
footprint indicators across multiple input-output databases with a single,
reproducible pipeline.

The implementation is a streamlined rework of the exploratory `review/`
scripts. A single notebook orchestrates the runs, configuration is kept in
`paths.yml` and `database_properties.py`, and greenhouse-gas aggregation is
delegated to MARIO through `Database.calc_ghg`.

## What this repository does

The workflow computes electricity-related GHG intensity and footprint results
for the database combinations configured in `database_properties.py`, including:

- EXIOBASE monetary IOT releases (`ixi` and `pxp` systems)
- EXIOBASE hybrid results (`3.3.18_shocked`)
- EORA26
- EMERGING
- GTAP
- GLORIA

Each run exports long-form CSV files, which are then converted from monetary
units to `g/kWh` using country-year electricity prices and merged with
additional non-IO sources into a single physical comparison table.

## Data sources & licensing

The pipeline code, documentation, and the figures and datapoints derived by the
authors are released under the Creative Commons Attribution 4.0 International
License (CC BY 4.0); see [`LICENSE`](LICENSE).

Redistributed values from third-party sources are limited to the specific
datapoints shown in the article's figures and remain subject to their upstream
licenses. No complete third-party database is included in this repository — the
raw input–output tables must be obtained from their original providers (paths
are configured in `paths.yml`). IEA emission factors are licensed and are
therefore excluded entirely.

| Source | Terms as used here |
| --- | --- |
| NXSUT 3.0 (eNextGen supply–use model) | CC BY 4.0 |
| EXIOBASE (monetary IOT; hybrid SUT) | CC BY 4.0 |
| EMERGING | CC BY 4.0 (Zenodo) |
| GTAP v11 | CC BY 4.0 — single commodity × 28 regions (as permitted); electricity prices released with the article |
| EMBER | CC BY 4.0 |
| eGRID | US EPA, public |
| NREL / IPCC / JRC | CC BY 4.0 — datapoints from the article's supplementary material |
| EORA26 | Academic licence — only the article's datapoints |
| GLORIA | CC BY-NC 3.0 — only the article's datapoints |
| Ecoinvent v3.4 (via Steubing et al. 2022) | CC BY-NC 4.0 — from the Steubing et al. (2022) supplementary material |
| Electricity Maps | Proprietary — only the article's datapoints |
| IEA | Licensed — excluded from this repository |

The input–output engine, MARIO, is open-source (Tahavori et al. 2023,
<https://doi.org/10.5334/JORS.473>).

## Repository layout

```
common.py                         path resolution, GHG reshaping, CSV export helpers
database_properties.py            database versions, years, systems, GWP factors, labels
paths.yml                         full local path templates for each database
plots.py                          plotting helpers for Figure 2
README.md                         project overview and usage notes
run.ipynb                         main execution notebook, one section per database
emission factors/                 physical comparison inputs and merged outputs
	input-output tables/            exported IO-based emissions tables used in the physical conversion step
	other sources.xlsx              non-IO comparison sources appended in the notebook
	physical_efs.csv                merged physical comparison table in g/kWh
plots/                            generated figure outputs
	figures/                        exported SVG/JPG/TIFF versions of Figure 2
support/                          auxiliary spreadsheets used by parsing and plotting
	EXIOBASE_ixi_aggregation.xlsx   EXIOBASE ixi aggregation mapping
	EXIOBASE_pxp_aggregation.xlsx   EXIOBASE pxp aggregation mapping
	Electricity_Prices.xlsx         country-year electricity prices used for unit conversion
```

## Requirements

- Python environment with the dependencies used by the notebook and helper scripts
- A local MARIO installation with `Database.calc_ghg` available
- Access to local copies of the input-output databases referenced in `paths.yml`
- Plotting dependencies used in the notebook, including `matplotlib`
- Optional exchange-rate and country-code helpers used in the physical-unit conversion step (`forex_python`, `country_converter`)

## How to use it

1. Configure your data paths in `paths.yml`.
	Each database entry is a full local path template. Update those paths so they point to your own copies of EXIOBASE, EORA26, EMERGING, and GLORIA.

	This is intentionally explicit: the repository no longer relies on a separate `shared` root plus user initials to reconstruct the full paths.

2. Prepare the Python environment.
	Activate the environment you use for MARIO and make sure the MARIO version you are running exposes `Database.calc_ghg`.

3. Open `run.ipynb`.
	The notebook is the main entry point. Each section loads one database, computes the aggregated GHG indicator, filters the electricity activities or commodities of interest, and exports a CSV to `export/`.

4. Run only the database sections you need.
	The available versions, years, systems, GWP factors, and electricity labels are defined in `database_properties.py`.

5. Convert the monetary results to physical units.
	The notebook converts all selected monetary estimates to `g/kWh` using the electricity-price table in `support/Electricity_Prices.xlsx`, harmonises country codes, and writes the combined table to `emission factors/physical_efs.csv`.

6. Generate Figure 2.
	The plotting cell loads `physical_efs.csv`, maps each source to the plotting labels used in the manuscript, and creates the 4-panel comparison figure.

7. Export high-resolution figures.
	The final notebook cell saves the current figure to `plots/figures/` in `svg`, `jpg`, and `tiff` formats.

## Outputs

- Per-database CSV files named from database, table, version, system, and year
- `emission factors/physical_efs.csv`, a merged table harmonised to `g/kWh`
- High-resolution figure exports in `plots/figures/`

## Adapting the repository

- To run the project on another machine, replace the absolute path templates in `paths.yml` with paths valid on that machine.
- To change years, versions, systems, or electricity labels, edit
	`database_properties.py`.
- To change export behaviour or output naming, update the helpers in
	`common.py` and `plots.py`.

Legacy note: `common.py` still accepts the older `shared` + `user` configuration format for backwards compatibility, but the repository now uses explicit per-database paths by default.

## Corrections

- **2026-07-27 — SM2 unit label (blogpost Figure 1).** In
	`Citterio_JIE_2026_SM2.xlsx`, sheet *LCCI by technology*, the 29 IPCC and
	NREL life-cycle rows were labelled `kg/kWh` in the `Unit` column while their
	`GWP100` values are actually in `g/kWh` (e.g. IPCC coal = 820, natural gas =
	490). The blogpost pipeline (`blogpost/query_figure1.py`) multiplies
	`kg/kWh` values by 1000, so those points were inflated ×1000 in Figure 1
	(life-cycle view) — e.g. coal ≈ 1,050,000 gCO₂eq/kWh. The `Unit` label was
	corrected to `g/kWh` (values unchanged); the numbers themselves were always
	the intended g/kWh. Only the IPCC/NREL life-cycle series were affected;
	direct factors and all other sources were already correct.
