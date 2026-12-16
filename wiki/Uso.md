# Uso

[↑ CFe](README.md) | [Metodo](Metodo.md) | [Sviluppo](Sviluppo.md)

## Leggere un risultato

1. Apri `emission factors/physical_efs.csv` con un lettore CSV. Importa `Version` come testo per conservare i numeri di versione.
2. Scegli un territorio in `Region` e un anno in `Year`. Per una prima prova filtra `AT` e `2017`.
3. Scegli la grandezza in `Flow`. Confronta righe con lo stesso flusso e controlla `Item`, `Unit`, `Table` e `System` prima di cambiare banca dati.
4. Annota `Database`, `Version`, `Type` e il valore. Se due stime differiscono, verifica come ciascuna rappresenta la generazione e la distribuzione.

## Esempio verificabile

Nella tabella alla revisione `914da39`, la riga austriaca del 2017 per EXIOBASE 3.10.2, IOT, sistema `ixi`, voce `Production T&D of electricity`, riporta circa 24.87 g/kWh per `Intensity`. Se ti serve l’impronta lungo la filiera cerca `Footprint` a parità di coordinate.

Per visualizzare i confronti usa la sezione Figure 2 di `run.ipynb` e la tabella già inclusa. Le immagini esportate si trovano in `plots/figures/`.
