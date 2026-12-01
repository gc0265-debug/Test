---
name: coordinamento-giornaliero-gc
description: >
  Struttura il coordinamento operativo quotidiano con il GC/committente in
  cantiere di arredamento contract su misura (hotel, ville, retail): diario
  di cantiere giornaliero (squadre presenti, attività svolte, eventi) e
  registro delle richieste/azioni assegnate dal GC con scadenze e
  follow-up. Usa questa skill per: diario di cantiere, briefing mattutino,
  debrief serale, richiesta del GC, azione assegnata dal GC, cosa è stato
  fatto oggi, presenze squadre oggi, o quando l'utente riporta eventi
  della giornata di cantiere o riceve una richiesta ad hoc dal GC. Diversa
  da reportistica-brandizzata (che genera il report formale settimanale):
  questa skill copre il tracciamento quotidiano informale che poi
  alimenta il report settimanale. NON usare per aprire una non
  conformità (usa gestione-non-conformita) o una snag list di collaudo
  (usa logistica-e-collaudo) — se un'azione del GC riguarda uno di questi
  ambiti, rimanda alla skill specifica.
---

# Coordinamento Giornaliero con il GC — Diario Cantiere & Azioni

## Overview

Oggi il coordinamento giornaliero con il GC avviene su canali diversi a
seconda del giorno (di persona, WhatsApp, email), senza una traccia
scritta sistematica. Questa skill non cambia il canale — continua a
comunicare come preferisci — ma strutturata sempre la traccia:
**cosa è successo oggi** e **cosa il GC ti ha chiesto di fare**.

Due funzioni:
1. **Diario di cantiere giornaliero**: registro cumulativo, una riga/voce
   per giorno
2. **Registro azioni GC**: richieste puntuali del GC con scadenza e stato

---

## Modulo 1 — Diario di Cantiere Giornaliero

### Briefing mattutino

A inizio giornata, raccogli (o genera da planning già noto):
- Data
- Squadre/fornitori presenti previsti
- Attività pianificate per la giornata
- Eventuali criticità aperte da seguire (richiama sinteticamente da
  `gestione-non-conformita` o `cantiere-sicurezza-onboarding` se
  rilevanti per la giornata)

Genera una sintesi breve, pronta da condividere col GC nel canale che
preferisci quel giorno (messaggio o a voce come traccia per te).

### Debrief serale

A fine giornata, raccogli:
- Attività effettivamente completate (vs. pianificate — segnala
  scostamenti)
- Eventi rilevanti (arrivi merce, NC rilevate, visite, richieste GC
  ricevute)
- Criticità emerse

Aggiorna il diario cumulativo con la voce del giorno. Non riscrivere le
voci dei giorni precedenti — il diario è una sequenza cronologica,
sempre in ordine di data.

### Perché conta

Il diario di cantiere è spesso l'unica prova documentale in caso di
contestazioni su tempistiche o responsabilità — va tenuto con
continuità, anche nei giorni "senza eventi particolari" (in quel caso
una voce minima è comunque meglio di un buco nella sequenza).

---

## Modulo 2 — Registro Azioni GC

### Apertura azione

Ogni volta che il GC chiede qualcosa (non una NC, non una richiesta di
snag list — una richiesta operativa generica: anticipare una consegna,
verificare un accesso, coinvolgere una squadra aggiuntiva, fornire un
documento), registra:
- Data richiesta
- Descrizione della richiesta
- Chi deve eseguirla (tu, una squadra, il fornitore)
- Scadenza (se il GC non la dà esplicitamente, chiedila o proponi una
  scadenza ragionevole e falla confermare)
- Stato: Aperta / In corso / Chiusa

Se la richiesta riguarda in realtà una non conformità o un punto di
collaudo, segnalalo e rimanda alla skill corretta invece di trattarla
qui come azione generica.

### Monitoraggio

Segnala proattivamente le azioni in scadenza entro 24h e quelle scadute
senza essere chiuse — è il punto più delicato: un'azione del GC
dimenticata pesa sulla percezione di affidabilità del coordinamento più
di molti altri problemi operativi.

### Chiusura

Chiudi un'azione solo dopo conferma che è stata effettivamente
completata, non alla sola assegnazione.

---

## Output

### Diario di cantiere (registro cumulativo)

Formato tabellare, una riga per giorno: data, squadre presenti,
attività svolte, eventi, criticità. Utile sia come archivio interno
sia come base dati per il report settimanale di `reportistica-brandizzata`
(l'aggregazione delle voci giornaliere della settimana velocizza la
stesura dell'executive summary).

### Registro azioni GC

Tabella: azione, data richiesta, responsabile, scadenza, stato — con
evidenza (colore) per azioni scadute o in scadenza <24h.

### Sintesi giornaliera (messaggio breve)

3-4 righe pronte da inviare al GC nel canale del giorno, tono diretto e
fattuale — non serve la formalità del report settimanale brandizzato,
qui conta la rapidità.

Per i template dettagliati leggi `references/template-diario-e-azioni.md`.

---

## Metriche di tempo risparmiato

**Baseline**: nessuna traccia scritta sistematica → rischio di
ricostruire a memoria a fine settimana (per il report) e rischio reale
di perdere richieste del GC non formalizzate.

**Tempo**: tenere il diario/registro in modo strutturato ogni giorno
richiede pochi minuti, ma **fa risparmiare 20-30 minuti a fine
settimana** nella stesura del report (dati già pronti invece di
ricostruiti) — collegamento diretto con `reportistica-brandizzata`.

```
Risparmio stimato: 20-30 min/settimana sulla reportistica + rischio ridotto di azioni GC dimenticate (valore non quantificabile in ore ma rilevante per la reputazione professionale)
```

---

## Errori da evitare

- **Non saltare i giorni "senza eventi"**: una sequenza continua nel
  diario ha valore proprio perché continua, non solo nei giorni con
  criticità.
- **Non chiudere un'azione GC senza conferma di completamento reale.**
- **Non confondere un'azione GC con una NC o un punto di collaudo**:
  se lo è, rimanda alla skill specifica.
- **Non lasciare un'azione GC senza scadenza**: se il GC non la dà,
  proponila tu e falla confermare — un'azione senza scadenza è
  destinata a restare aperta indefinitamente.
