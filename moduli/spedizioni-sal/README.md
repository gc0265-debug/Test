# Spedizioni → SAL di fornitura

Modulo che importa le packing list dei fornitori, aggrega le righe per **WP, piano,
zona e sezione** e le confronta con le voci dell'offerta per calcolare **quanto è
stato spedito a SAL**, in quantità (nell'unità di misura dell'offerta) e in percentuale.

Riparte dal riepilogo fatto a mano sulla packing list della **Sped17 del 27.10.26**
(Piano 5°, Boiserie L5 Area 2/3, sezioni A-A…D-D, codici FBL-120, TM-100, TMP-110)
e ne rende il procedimento ripetibile su ogni spedizione.

WP della commessa 2514RW: **WP1 FOH, WP2 CORRIDOI, WP3 SUITE, WP4 SCALA B, WP5 20 room**.
L'offerta 2514RWQ01_R03 è l'offerta FOH: tutte le sue sezioni ricadono in WP1 FOH
(`config/mappatura_2514RW_FOH.json`). Le altre offerte avranno il proprio file di mappatura.

## Uso

```bash
pip install -r requirements.txt
python -m spedizioni_sal \
  --offerta "Offerta 2514RWQ01_R03 PER FATTURAZIONE - ITALIA FOH.xlsm" \
  --packing "27.10.26_sped17 Packing List.xlsx" --spedizione 17 --data 2026-10-27 \
  --mappatura config/mappatura_2514RW_FOH.json \
  --registro registro_spedizioni_2514RW.json \
  --out 2514RW_Sped17_Riepilogo_SAL.xlsx --csv 2514RW_Sped17_righe.csv
```

L'offerta `.xlsm` si legge **senza eseguire macro** (valori salvati dall'ultimo calcolo di Excel).
Con un PDF (`--packing ...pdf`) numero e data di spedizione si leggono dal documento.

Prova con i dati di esempio (sintetici):

```bash
python esempi/genera_esempi.py
python -m spedizioni_sal --offerta esempi/offerta_esempio.xlsx \
  --packing esempi/packing_list_esempio_sped17.xlsx --spedizione 17 --data 2026-10-27 \
  --mappatura config/mappatura_2514RW_FOH.json --out riepilogo_esempio.xlsx
python -m pytest tests        # oppure: python -m unittest discover tests
```

## Regole di calcolo

1. **Collegamento riga → voce**: stesso piano e stesso codice (e stesso WP se la
   riga lo indica). Se le voci possibili sono più di una, serve la chiave `zone`
   nella mappatura (`"L5|Area 2": "ROOFTOP BAR - PIANO L5"`); altrimenti la riga
   resta **ambigua**. Nessuna riga viene attribuita per somiglianza.
2. **Quantità nell'UM dell'offerta**
   - m²: pezzi × lunghezza × larghezza / 1.000.000
   - ml: pezzi × lunghezza / 1.000
   - nr (voci a corpo): non si ricava dai colli. Va indicata nella colonna
     `Q.ta UM offerta` della packing list (es. 0,5 se è spedita metà della voce),
     altrimenti la riga è "a corpo, da valorizzare".
   - Le misure composte (es. `220+30`) si sommano e la riga porta una nota.
   - Righe senza misure (es. `- - -`) restano "senza misure": non entrano nel SAL.
3. **Progressivo** = spedizioni precedenti nel registro + questa spedizione.
   Le colonne "Qty Item" dell'offerta **non** si sommano: la stessa quantità può
   comparire su due spedizioni con quote diverse (40% e 60%) o come acconto in euro
   ("X"). Sono riportate solo a confronto.
4. **Valore** = quantità × prezzo unitario al 100%. Quote di maturazione, acconti,
   ritenute e recuperi si applicano nel SAL (skill `sal-controller`), non qui.

## Uscite

Excel di riepilogo con fogli:

| Foglio | Contenuto |
|---|---|
| Riepilogo SAL | per voce d'offerta: spedito, % della spedizione, progressivo, % progressivo, residuo, valore; confronto con quanto l'offerta riporta per la stessa spedizione |
| Per WP | valore spedito e progressivo per WP |
| Zona-Sezione | pezzi, colli e quantità per WP / piano / zona / sezione / codice |
| Colli | contenuto di ogni collo esterno (cassa/pallet) |
| Non riconciliate | righe non collegate o non misurabili, con il motivo |
| Dettaglio righe | tutte le righe importate, normalizzate, con origine (file, riga/pagina) |
| Controlli | avvisi: superamenti della quantità d'offerta, righe senza quantità, voci che l'offerta valorizza per la spedizione ma che la packing list non contiene |

CSV (`--csv`, separatore `;`): le righe normalizzate, formato di scambio con l'app
*Perimetro commessa*. Colonne: `spedizione, data, collo, wp, piano, zona, sezione,
parte, codice, descrizione, pezzi, colli, lunghezza_mm, larghezza_mm, altezza_mm,
um, qta_um, riga_offerta, sezione_offerta, stato, note, origine`.

Registro (`--registro`, JSON): quantità spedite per voce e per spedizione, per i
progressivi. Reimportare una spedizione la sostituisce senza doppi conteggi.

## Formato della packing list Excel/CSV

Le colonne si riconoscono dal nome, in italiano o in inglese (come nelle packing
list bilingui). Minime: **Piano, Codice, Pezzi**. Riconosciute anche: Pallet/Collo,
Blocco, Zona/Area, Tipologia/Sezione, Nome parte, Descrizione, Nr. Colli,
Lungh./Largh./Alt. (mm), Q.ta UM offerta, WP. Vedi `esempi/packing_list_esempio_sped17.xlsx`.

## Limiti noti

- **Import PDF sperimentale**: il parser segue l'impaginazione della packing list
  GILI (blocchi di colonne in sequenza), provato su testo sintetico con la stessa
  struttura, **non ancora sul PDF reale della Sped17**. Se su una pagina i conteggi
  non tornano (nomi parte, righe quantità, sezioni, misure) la pagina non viene
  indovinata: finisce tra i controlli come "da verificare". Le pagine con merce
  diversa dai pannelli (marmi, arredi a corpo) vanno inserite in Excel.
- I dati di esempio sono **sintetici**: il repository è pubblico, offerta e packing
  list reali restano fuori.
- Il "TOTALE FATTURATO" dell'offerta è calcolato da una macro (somma per colore
  della cella): non viene replicato.
