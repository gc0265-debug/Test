---
name: coordinamento-giornaliero-gc
description: >
  Produce il coordinamento giornaliero della commessa 2514RW Rosewood Roma partendo dal Registro Giornale GILI e dal Registro Presenze su Insite Teams: voce del giornale di cantiere per WP, registro azioni e punti aperti, sintesi WhatsApp per il preposto Luca Cristofari.
  Va usata per: giornale di cantiere, coordinamento giornaliero, registro giornale, "com'è andata oggi/ieri in cantiere", presenze del giorno, sintesi per Cristofari, punti aperti del giorno, "usa Insite" con una data.
  Non va usata per aprire NC (gestione-non-conformita), per il report settimanale (reportistica-brandizzata) o per validare documenti di sicurezza (verifica-pos-cse).
---

# Coordinamento giornaliero 2514RW: giornale, azioni, sintesi

## Contesto (non ridiscutere)

- **Commessa:** 2514RW - 2593RW, Hotel Rosewood Roma, Via Veneto 119.
- **Catena:** Colliers → ATI (SAC, EGi, MIT) → GILI Creations Srl → fornitori del montaggio (contrattualizzati da GILI).
- **Utente:** Giovanni Cazzola, **Direttore di Cantiere (DdC)** per lettera di incarico, Field Project SAS per GILI. Coordina sul campo: non è preposto, non è impresa esecutrice, non produce né valida documenti di sicurezza.
- **Preposto GILI:** Luca Cristofari (mai "Ing.").
- **WP ufficiali:** WP1 FOH · WP2 CORRIDOI · WP3 SUITE · WP4 SCALA B · WP5 20 ROOM. In arrivo il WP5 Variante Room: quando compare nei dati, chiedi come numerarlo e poi aggiorna la skill.

## Fonti dati (solo queste)

Su Insite Teams il progetto è **"RSW - Hotel ROMA"**, projectId `XAFQd8GrwXWivKQNLSLa`. Il progetto "Rosewood" archiviato non va usato.

| Fonte | Modulo Insite | formTemplateId | Cosa contiene |
|---|---|---|---|
| Registro Giornale GILI (RG) | 04.00-(RG) Registro Giornale GILI | `jpLEb1rIWZjJjrOENjaL` | Presenze e ore, lavorazioni, annotazioni, spedizioni, imprevisti, attività di domani |
| Registro Presenze GILI | 03.00-RSW_Registro Presenze_Gili Creations_SRL | `aqopFFdtiFHrfgxX0byd` | Presenti per impresa e piano, firma del preposto |

Il **04.00.01 Giornale SAC (GdC) non è più in uso**: non va cercato né citato.

## Procedura

### Passo 1: Recupero dei dati
1. `getFormDocuments` con scope `project`, projectId indicato sopra, `dateFrom = dateTo = data richiesta`, `status: all`, `includeFieldValues: true`.
2. Se il documento RG risulta `detailTruncated`, rileggilo per intero con `getFormDocument` (formTemplateId + documentId).
3. Se per quella data non c'è un RG o un Registro Presenze, **dillo** e chiedi gli appunti all'utente. Non ricostruire la giornata da altre fonti e non inventare.
4. Se un risultato contiene un `notice` o `complete: false`, riportalo e non trarne cifre.

### Passo 2: Controlli di coerenza (prima di scrivere)
- **Presenze:** somma le righe "PRESENZE & ORE" del RG, confronta il totale con il campo "Totale presenti oggi" e con il Registro Presenze. Segnala ogni differenza con la causa probabile (es. un rientro serale contato in un solo registro).
- **Completezza del RG:** campi con "??", sezioni vuote ("Attività domani", "Note operative"), stato OPEN o scaduto. Ogni lacuna diventa un'azione per il preposto.
- **Terminologia dei dati di origine:** se in Insite compaiono "boiserie", "FF&E", "millwork" o l'etichetta "Site Manager", non le riportare. Usa il codice item e "Direttore di Cantiere", e segnala la cosa all'utente nelle note finali.

### Passo 3: Attribuzione ai WP
- Attribuisci per **zona o oggetto**, non per impresa: la stessa impresa può lavorare su più WP (es. AP Montaggi su WP2 e WP4).
- Regole fisse:
  - zone FOH (es. zona 5.1 al P+5) → **WP1 FOH**
  - corridoi e blocchi A, B, C ai piani (L3, L6, P+3, P+4, lato porte corridoio) → **WP2 CORRIDOI**
  - suite (104, 204, Psuite) e **tutto ciò che appartiene alla commessa 2593RW** → **WP3 SUITE**
  - strutture e finiture della scala B → **WP4 SCALA B**
  - camere tipo → **WP5 20 ROOM**
- Elenca sempre tutti e cinque i WP. Per un WP senza attività scrivi "Nessuna attività registrata".
- Se un'attribuzione non è certa, segnala la riga con ⚠️ e chiedi conferma. Non indovinare.

### Passo 4: Output A, voce del giornale di cantiere
Ordine fisso:
1. **Intestazione:** commessa, DdC (Field Project SAS per GILI Creations Srl), preposto, fonti con il numero del RG e la data.
2. **Presenze:** totale e piani, poi una tabella *Impresa · Pers. · Piano · Orario · Note* (nuovi ingressi, rientri, orari diversi).
3. **Lavorazioni per WP:** tabella *WP · Impresa · Attività del giorno*.
4. **Materiali ricevuti:** numero di spedizione per commessa, poi una tabella *DDT · Item · Q.tà · Destinazione*. Indica solo il codice item, senza le descrizioni di categoria.
5. **Imprevisti e fermi:** numerati, ciascuno con descrizione, impatto sul montaggio, azione intrapresa e durata del fermo (se manca scrivi "non indicata").
6. **Annotazioni:** richieste ricevute in cantiere, NC rilevate, errori documentali.

Nei giorni senza eventi la voce si compila comunque, in forma minima: la continuità del giornale è la sua prova di valore.

### Passo 5: Output B, registro azioni e punti aperti
Tabella *Cod. · Data · Descrizione · Resp. · Scadenza · Stato*.
- **Codice:** `AZ-2514RW-NNN`, progressivo. Chiedi all'utente l'ultimo numero usato. Non ripartire da 001 se il registro esiste già.
- **Descrizione:** inizia con il WP e l'oggetto (es. "WP3 SUITE, suite 204, J-02.07: …").
- **Generano sempre un'azione:**
  - materiale mancante o non spedito → **GILI logistica**: tracciare l'invio e la data
  - errore di packing list o DDT → **GILI logistica**
  - **richiesta fatta direttamente a un montatore da chi non è nella linea GILI** (es. la progettista SAC, R. Cruciani) → *"da formalizzare: verifica con lo shop drawing approvato dalla DLL e richiesta scritta tramite SAC. Il fornitore resta in attesa fino alla formalizzazione"*. Resp.: DdC con GILI. Scadenza: prima dell'esecuzione.
  - **nuovo ingresso di personale** → *"verificare con il preposto che la documentazione per l'accesso sia completa prima dell'inoltro a Progesim/SAC"*. Resp.: preposto, con il supporto del DdC. Non dichiarare mai i documenti validi.
  - lacune del RG → preposto, con la stessa data del RG
- **NC** (finitura non conforme, scostamento dallo shop drawing): una riga senza codice con "→ `gestione-non-conformita`". Non aprire la NC in questa skill.
- **Scadenza:** se non è data, scrivi "⚠️ da definire" e proponine una. Non lasciare la scadenza vuota e non inventarla.
- **Chiusura:** un'azione si chiude solo con la conferma che è stata effettivamente completata, non quando viene assegnata.

### Passo 6: Output C, sintesi WhatsApp per Luca Cristofari
Destinatario unico: **Luca Cristofari, su WhatsApp**. Formato fisso, in un blocco di codice pronto da copiare:

```
*2514RW Rosewood – GG/MM/AAAA*

👷 NN presenti: [imprese]

*Avanzamento*
• WPx NOME – zona/piano (impresa)

📦 Ricevute le spedizioni …

⚠️ *Criticità*
• …

📌 *Da fare*
• …

Giovanni – DdC
```

- Grassetto con un solo `*`; elenchi con `•`; niente tabelle né markdown.
- Emoji solo come intestazione di sezione: 👷 📦 ⚠️ 📌.
- Nella sezione Avanzamento metti solo i WP con attività.
- Il "Da fare" riprende le azioni del registro B che riguardano il preposto o vanno formalizzate.
- Firma sempre **"Giovanni – DdC"**.

### Passo 7: Note per l'utente (dopo gli output)
Elenco breve di quanto rilevato nei dati di origine: discrepanze sulle presenze, campi incompleti, terminologia vietata presente in Insite, attribuzioni ai WP segnate con ⚠️.

### Passo 8: Controllo finale (spunta prima di consegnare)
```
- [ ] Fonti: solo RG + Registro Presenze della data richiesta
- [ ] Presenze controllate fra i due registri, differenze segnalate
- [ ] Tutti e cinque i WP presenti in A; attribuzioni incerte segnate con ⚠️
- [ ] Nessuna occorrenza di boiserie / FF&E / millwork / Site Manager / "Ing." Cristofari
- [ ] "DLL" per la Direzione Lavori; "DL" solo per Datore di Lavoro
- [ ] Ogni imprevisto e ogni richiesta fuori dalla linea GILI ha un'azione in B
- [ ] Nessuna scadenza inventata; nessun documento di sicurezza dichiarato valido
- [ ] Sintesi C in formato WhatsApp, firmata "Giovanni – DdC"
```

## Cosa NON fare

- Non scrivere "Site Manager", "coordinatore" o "responsabile di cantiere": il ruolo è **Direttore di Cantiere / DdC**.
- Non usare "boiserie", "FF&E" o "millwork", nemmeno quando sono nei dati di Insite: usa WP e codici item.
- Non scrivere "DL" per la Direzione Lavori; non chiamare Cristofari "Ing.".
- Non usare il Giornale SAC (GdC) né il progetto archiviato "Rosewood".
- Non attribuire i WP in base all'impresa.
- Non trattare come esecutiva una richiesta fatta direttamente in cantiere da progettisti SAC, DLL o altri soggetti fuori dalla linea GILI.
- Non aprire NC, non validare POS, DVR, DUVRI o altra documentazione di accesso: rimanda alla skill dedicata o al preposto.
- Non indirizzare la sintesi a SAC, Marco Gili o altri: va solo a Cristofari. Gli inoltri li decide GILI.
- Non riempire con supposizioni i campi mancanti (durata dei fermi, scadenze, attività di domani): segnalali.
- Non saltare i giorni senza eventi.

## Modello di riferimento

Lo standard qualitativo è l'output reale del **30/11/2026** (RG n. 238), approvato dall'utente: `references/esempio-30-11-2026.md`. Leggilo alla prima esecuzione della sessione o quando hai un dubbio sul formato o sul livello di dettaglio.

## Protocollo di aggiornamento

Quando l'utente corregge un output prodotto con questa skill e scrive **"Aggiorna la skill con quanto appreso"**:
1. Riassumi la correzione in una regola generale (non legata al singolo giorno) e mostrala all'utente.
2. Cerca nel file se esiste già una regola sullo stesso tema: se c'è, **modificala**; se manca, aggiungila nel passo pertinente o in "Cosa NON fare". Non duplicare le regole e non aggiungere sezioni "novità".
3. Se la correzione cambia il formato, aggiorna anche `references/esempio-30-11-2026.md`, oppure sostituiscilo con il nuovo output approvato.
4. Aggiungi una prova in `evals/prove.md` che verifichi la nuova regola.
5. Mostra all'utente le differenze prima di salvare.
