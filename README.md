# Electricity carbon footprint

This repository accompanies the manuscript currently under review at the
Journal of Industrial Ecology, "Carbon footprint of electricity: a systematic
methodological and quantitative review". It collects the workflow used to
calculate and compare electricity carbon footprint indicators across multiple
input-output databases with a single, reproducible pipeline.

The implementation is a streamlined rework of the exploratory `review/`
scripts. A single notebook orchestrates the runs, configuration is kept in
`paths.yml` and `database_properties.py`, and greenhouse-gas aggregation is
delegated to MARIO through `Database.calc_ghg`.

## Wiki

[English workflow](wiki/approfondimenti/Workflow.md) | [Input data and figures](wiki/approfondimenti/Workflow.md#how-to-use-it)

[Indice](wiki/README.md) | [Uso](wiki/Uso.md) | [Metodo](wiki/Metodo.md) | [Sviluppo](wiki/Sviluppo.md)

Start with [the comparison table](emission%20factors/physical_efs.csv) to inspect existing results. To reproduce them, open [run.ipynb](run.ipynb) and configure the local data sources. The electricity price workbook is excluded from Git.
