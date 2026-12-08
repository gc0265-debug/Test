# Perimetro commessa

Web app per costruire il perimetro di una commessa di arredi su misura (hotel, ville private, retail)
e misurare il SAL sul materiale spedito in cantiere. Separata dalle altre app del repository: nessun
server, nessuna dipendenza da installare.

## Come si apre

- **File unico**: `Perimetro-commessa.html` (generato con `python3 crea-file-unico.py`) contiene
  anche la libreria Excel: doppio clic e si apre nel browser, anche senza rete.
- **Dalla cartella**: aprire `index.html` lasciando accanto la cartella `vendor/`.

I dati restano nel browser (IndexedDB, salvataggio automatico). Per tenerne copia, cambiare computer
o passarli a un collega: scheda **Importa e salva → Esporta commessa (JSON)**, e poi Importa.

## Struttura dei dati

Allineata al modello dati di progetto v0.1 (`/mnt/project-files/perimetro/modello-dati-v0.1.json`):

- **Commessa** → **Work Package** (con sotto-voce: per la 2514RW, WP5 20 room › Variante Room)
- **Luoghi** ad albero: piano › area › stanza › sotto-zona. Il WP si assegna all'area.
- **Righe d'offerta**: codice, descrizione, UM, quantità, prezzo unitario, note, categoria, area,
  riferimento al file e alla riga d'origine. L'offerta arriva fino all'area.
- **Allocazioni**: quota di una riga d'offerta su una stanza o sotto-zona (dal key plan).
- **Spedizioni** (numero, data, DDT, packing list) e **righe spedite** verso la riga d'offerta,
  con maturazione: quantità × PU (100%), quota percentuale (40/60%), oppure acconto in euro.

Categorie: rivestimenti pareti, porte, soffitti, pavimenti; arredi a parete; bagni; corridoi;
free standing; imbottiti; illuminazione.

## Importazione dell'offerta Excel

Letta nel browser con SheetJS, **senza eseguire macro**. Riconosce il formato dell'offerta GILI:

- sezioni `AREA - PIANO X` → piano e area (create se mancano); `TOTAL …` chiude la sezione;
  si ferma a `SERVICES`; sezioni senza piano (es. "sample text") vengono saltate e segnalate;
- righe con ITEM numerico: codice, descrizione, UM, Q.tà, PU, note;
- coppie di colonne `Sped NN - data` (Qty Item / VENDUTO TOTALE): ogni cella diversa da zero
  diventa una registrazione "maturato in offerta". Se il valore è 40% o 60% di Q.tà × PU è una
  quota; se la quantità è `X` è un acconto con l'importo della cella accanto; altri rapporti
  vengono segnalati.

Reimportare lo stesso file aggiorna le righe e conserva categorie e allocazioni.

La colonna TOTALE FATTURATO dell'Excel usa la funzione VBA `SommaCellePerColore` (somma per colore
della cella): non viene letta.

## SAL

- **SAL spedito**: quantità spedite da packing list / DDT (o inserite a mano), fino alla quantità
  d'offerta, × prezzo unitario, rapportate al valore d'offerta. Per WP, piano, area, categoria e,
  pro-quota sulle allocazioni, per stanza o sotto-zona sul key plan.
- **Maturato in offerta**: valori delle colonne `Sped NN` del file d'offerta (quote 40/60% e
  acconti compresi), mostrati solo a confronto perché sono registrazioni di fatturazione e non
  quantità fisiche.

## Packing list e DDT

Scheda **Spedizioni → Importa packing list / DDT**:

- il CSV normalizzato del modulo `moduli/spedizioni-sal` (colonne `spedizione`, `codice`, `qta_um`,
  `sezione_offerta`, `riga_offerta`, `stato`…) viene riconosciuto da solo: entrano solo le righe
  `riconciliata`, abbinate per sezione e codice; le altre vengono elencate;
- qualsiasi altro Excel/CSV: si scelgono le colonne codice, quantità e, se serve, area.

I dati delle offerte non sono salvati nel repository: si importano dal file.
