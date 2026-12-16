# Metodo

[↑ CFe](README.md) | [Uso](Uso.md) | [Sviluppo](Sviluppo.md)

## Quale grandezza stai confrontando?

Il codice in `common.py` estrae la riga dei gas serra dalle matrici MARIO. La colonna `Flow` identifica due letture della stessa voce.

| Flusso | Matrice | Interpretazione |
| --- | --- | --- |
| Intensity | `db.e` | Intensità diretta della voce selezionata |
| Footprint | `db.f` | Impronta comprensiva dei contributi a monte |

Per ogni modello controlla il profilo dei gas serra, la classificazione e il tipo di tabella. Una voce riferita a un’attività può avere un perimetro diverso da una riferita a un prodotto.

## Dal valore monetario al kWh

Il notebook armonizza i valori monetari in kg/EUR. Per le unità in dollari previste dal codice usa il cambio al 15 giugno dell’anno considerato. Abbina poi il prezzo dell’elettricità tramite territorio e anno.

Esempio didattico con intensità di 0.4 kg/EUR e prezzo di 0.25 EUR/kWh. Il prodotto vale 0.1 kg/kWh, pari a 100 g/kWh.

Il collegamento ammette più stime per uno stesso prezzo. Verifica che ci sia un solo prezzo per coppia territorio-anno, che nessuna riga resti senza prezzo e che l’unità originale sia riconosciuta. Un valore mancante resta da verificare. Le fonti già espresse in unità fisiche vengono aggiunte dopo la conversione.
