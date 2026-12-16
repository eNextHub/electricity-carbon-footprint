# Sviluppo

[↑ CFe](README.md) | [Uso](Uso.md) | [Metodo](Metodo.md)

## Riprodurre il calcolo

1. Prepara un ambiente con MARIO che esponga `Database.calc_ghg`. Verifica anche le dipendenze delle celle che vuoi eseguire, incluse quelle per valute e codici geografici.
2. In `paths.yml` configura le copie locali delle banche dati e controlla `export_dir`. In `database_properties.py` individua versioni, anni, sistemi ed etichette dell’elettricità.
3. Apri `run.ipynb` dalla radice. Esegui l’inizializzazione e la sezione della banca dati scelta. Verifica `OVERWRITE_POLICY` prima di riutilizzare i CSV esistenti.
4. Per la conversione controlla che i CSV siano nella cartella letta dalla cella, `emission factors/input-output tables/monetary`. Se modifichi la destinazione di esportazione, allinea anche la lettura.
5. Prepara `support/Electricity_Prices.xlsx` con le colonne `Region`, `Year` e `Value`. Git esclude questo file. Verifica la copertura prima di rigenerare il CSV finale.
6. Controlla l’unione con `emission factors/other sources.xlsx`. Salva a parte i risultati precedenti se vuoi confrontare due esecuzioni.

## Prima di condividere

Per ciascuna elaborazione conserva banca dati, versione, sistema, anno, fonte dei prezzi e criteri di conversione. Escludi i percorsi personali e i dati con restrizioni di distribuzione.
