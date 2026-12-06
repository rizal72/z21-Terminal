# Future Ideas

Idee non pianificate e non in roadmap. Nessuna di queste è stata decisa: sono qui perché il
ragionamento fatto valga se una torna utile. Quello che è stato costruito o scartato sta
nelle pagine di competenza, non qui.

## Notifiche

### Telegram o email

Notifiche remote per eventi critici:

- nessun passaggio ai gate per X minuti (consist fermo o deragliato)
- |Δt| oltre 2,0 s per più di 30 s (speed matching fallito)
- crash del backend, o power off inatteso dalla Z21

Config: token del bot e chat id per Telegram, oppure SMTP. UI: on/off per tipo di evento e un
pulsante di prova. Opzionale e disattivato di default. Le credenziali vanno in
`config.local.json`, che è gitignored.

### Notifiche push su PWA

Browser Push API con service worker, così la notifica arriva anche con la dashboard in
background. Utile quando si è lontani dal plastico.

## Dati e sessione

### Session replay

Rivedere una sessione passata come se fosse live: slider temporale, play/pausa, velocità
1x/2x/5x, con il pannello Δt e le posizioni sovrapposte. Serve a capire cosa è successo
quando il Δt è saltato, a mostrare come lavora il Virtual Mode, a confrontare prima e dopo
una taratura.

### Export CSV/JSON delle sessioni

La tabella `events` è già strutturata, quindi è più un lavoro di UI che di dati.

### Sync speed table dal database al roster JMRI

`sync_speed_table_to_jmri.py`, da lanciare sul Mac dove sta il roster: legge i CV67-94 dal
database, li scrive nell'XML della locomotiva (`<CVvalue name="N" value="V" />`), con backup
del file prima. Toglie il programming track per la Hornby TXS, che non si legge in POM, e
tiene il roster coerente con il reimport.

Contro: JMRI va chiuso durante la scrittura, o può sovrascrivere il file. Richiede SSH verso
il PC, e il venv del PC per la query.

## Controllo

### Autopilot

Rampa graduale invece del salto 0-60: accelerazione e decelerazione progressive, profili
"aggressivo", "morbido", "realistico". Meno stress meccanico e operazioni più credibili.

### Stazioni virtuali e fermate programmate

Un gate diventa una stazione: "consist 11, fermata al gate 1 per 10 s, poi prosegui". Fermata
automatica, countdown, ripresa alla velocità precedente, con un route builder che ordina i
gate.

### Zone di limite di velocità

Intervallo fra due gate con un tetto di velocità, applicato in automatico dalla posizione
YOLO. Serve per curve strette, tunnel, tratti problematici.

### Blocco di un consist

Un consist, un controller: chi lo prende lo blocca, gli altri lo vedono in sola lettura, con
rilascio dopo 5 minuti di inattività e sblocco forzato. Oggi due dispositivi possono
comandare lo stesso consist e vince l'ultimo comando.

### Session sharing con QR code

L'host mostra un QR, l'ospite lo scansiona e apre la stessa dashboard sincronizzata, con
token temporanei e password opzionale.

### Spectator mode

Dashboard in sola lettura per i visitatori: video, Δt, posizioni, nessun controllo. Utile per
uno streaming o per mostrare il plastico senza rischio di comandi accidentali.

## Manutenzione e diagnostica

### Decoder health

Lettura periodica di CV2, CV5, CV19, CV29 e confronto con una baseline salvata: un valore che
cambia è un sospetto reset o una corruzione. Pulsante "restore from baseline". Ha senso solo
per i decoder che si leggono in POM, quindi non per la Hornby.

### Function test mode

Ciclo F0-F28 con 1 s acceso e 1 s spento, e l'operatore segna quali funzioni non rispondono.
Produce un report per locomotiva.

### Backup e restore di tutte le CV

"Backup all CVs" in un file JSON per locomotiva, con lista dei backup, confronto fra due e
restore. Rete di sicurezza prima di esperimenti sulle CV, e disaster recovery dopo un reset
accidentale del decoder.

## Miglioramenti tecnici rinviati

### Camera I/O fuori dall'event loop (tracking daemon)

Nessuna lettura della camera sull'event loop di FastAPI, così una camera lenta o assente non
ritarda i comandi della dashboard.

Contesto misurato 2026-12-03: il tracking daemon è un task asyncio sullo stesso loop che
serve WebSocket, HTTP e i chunk MJPEG. Apre la camera (`setup_rtsp_stream`), la riapre dopo
un errore (`reconnect_rtsp_stream`) e legge ogni frame in modo sincrono. Con la camera sana
l'apertura blocca il loop circa 2,3 s a ogni avvio del daemon (apertura dashboard, modifica
di gate o consist, cambio modello dalle Settings) e il video si ferma. Con la camera lenta o
assente ogni apertura, riconnessione o lettura può bloccare fino al timeout RTSP (5 s), e
finché il loop è fermo aspettano anche i comandi, stop compreso.

Proposta minima: `await asyncio.to_thread(setup_rtsp_stream, ...)` e lo stesso per la
riconnessione; toglie il blocco all'avvio, non quello della lettura. Completa: il daemon
legge la camera da un thread suo che tiene l'ultimo frame, come fa già il video feed
(`_LatestFrame` in `video_feed.py`).

Contro: la versione completa tocca il cuore del tracking (temporizzazione dei frame, idle a
1 FPS, riconnessione, watchdog) e va provata staccando la camera con i treni in movimento.
Rinviata per non rischiare prima di una demo.

## Ordine di grandezza

- **Rapide**: notifiche Telegram, autopilot, function test mode (usano comandi e eventi che
  ci sono già).
- **Medie**: session replay, blocco del consist, decoder health, export delle sessioni.
- **Grandi**: stazioni e rotte, spectator mode con autenticazione.
- **Bloccate dall'hardware**: telemetria per locomotiva, che richiede una Z21 Black o Pro
  (`docs/MOTOR_LOAD_MONITORING.md`).
