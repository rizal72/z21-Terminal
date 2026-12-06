# Modalità consist: virtuale e DCC

Un consist può essere guidato in due modi, e la differenza è solo in cosa il decoder riceve.

- **DCC**: CV19 di entrambe le locomotive vale l'indirizzo del consist. I comandi di velocità
  vanno all'indirizzo del consist e la sincronizzazione la fa lo Z21.
- **Virtuale**: CV19 = 0, ogni locomotiva risponde al proprio indirizzo e il backend comanda lead e
  reference separatamente. Solo in questa modalità la compensazione di velocità può agire, perché
  richiede due comandi distinti.

Il mode vive in due posti: `virtual_mode` nella configurazione salvata (il documento `consists`) e
lo stato operativo nella tabella `consist_state` (mode, compensazione attiva, Δt, compensazione
accumulata). All'avvio `z21_manager._load_persisted_state` legge `consist_state`; se la riga manca
ricade su virtuale con compensazione attiva. Il perché e la logica del Δt stanno in
`CONSISTS.md`.

## Chi scrive CV19

Il percorso della dashboard è `backend/routers/config.py`, non più un metodo del consist manager:

- `POST /api/consists` crea il consist, virtuale per default, e scrive CV19 (0 oppure l'indirizzo
  del consist) in operations mode su entrambe le locomotive.
- `PUT /api/consists/{address}`, se il mode è cambiato nella richiesta, passa da
  `enable_virtual_mode` / `disable_virtual_mode` come il toggle. Scrivere solo CV19 lasciava lo stato
  operativo, quello che seguono i comandi di velocità, sul mode vecchio anche dopo un riavvio.
  Verifica offline: `test/check_consist_virtual_mode.py`.
- `DELETE /api/consists/{address}` scrive prima CV19 = 0 se il consist era in DCC, così le
  locomotive non restano legate a un consist che non esiste più: usa `enable_virtual_mode`, non
  `disable_virtual_mode`.
- Il toggle nel pannello (`ConsistController.jsx`) passa da WebSocket: `toggle_virtual_mode` e
  `toggle_auto_compensation` finiscono in `backend/websocket_handlers/ws_control.py`, che chiama
  `enable_virtual_mode` / `disable_virtual_mode` e salva lo stato in `consist_state`.

In tutti i casi la scrittura è in operations mode: nessun binario di programmazione, nessuna
locomotiva da spostare. Se una delle due scritture fallisce la configurazione è già salvata: la
risposta lo dice, invece di fingere che il mode sia applicato.

## Compensazione di velocità

Il loop gira su ogni Δt che il tracker pubblica: se il consist è virtuale, la compensazione è
attiva e la velocità non è zero, `set_speed` viene richiamato con `is_auto_compensation=True`
(`backend/websocket_handlers/ws_tracking.py`). Dentro `z21_manager.set_speed`:

- Sotto `|Δt| < warning` (soglia di `tracking.timing_thresholds`) la locomotiva adjust torna al
  valore richiesto in un colpo solo e la compensazione accumulata si azzera.
- Sopra `|Δt| > critical` l'adjust riceve uno scostamento fisso di 2 passi, in salita se è in
  ritardo, in discesa se è in anticipo. Solo l'adjust viene toccato.
- Fra `warning` e `critical` non si fa niente: è la banda morta che evita di inseguire il rumore
  delle detection.
- Ai limiti 0 e 126 la compensazione che non entra passa alla reference, e ogni cinque overflow
  consecutivi un avviso suggerisce di intervenire su CV2/CV5.
- Stop e retromarcia azzerano Δt e compensazione: la compensazione vale solo in marcia avanti.
  Questo è il motivo per cui il timing non ha senso in inversione.

Lo stato applicato (velocità e correzione di adjust e reference) viene salvato nel consist per la
UI, che mostra Δt e correzioni accanto al cursore.

Se il modello YOLO non si trova, `tracking_manager` disattiva e persiste la compensazione su tutti
i consist: senza Δt non c'è niente da inseguire, mentre il Virtual Mode resta disponibile.

## Limiti noti

- Servono due gate per consist e il tracking attivo, altrimenti Δt non arriva.
- Solo in avanti (vedi sopra).
- Il passo di 2 è empirico: corregge in fretta ma resta sensibile alla precisione delle detection.
- L'uscita proposta non è un PID: con gate lontani e pochi eventi per giro una regolazione continua
  avrebbe poco da inseguire.
- Le scritture CV19 su ESU e Hornby TXS sono verificate; su Zimo MX630 mai provate (la locomotiva
  non è in servizio).

## Decisioni e vicoli ciechi

- **CV19 in operations mode invece del binario di programmazione**: le locomotive restano sul
  plastico e il cambio di mode è un click, reversibile subito.
- **Virtuale come default alla creazione**: è il mode sicuro, le locomotive rispondono al proprio
  indirizzo e niente si muove in modo inatteso.
- **Compensazione proporzionale** (`int(Δt × 5)` passi, attiva oltre 100 ms) abbandonata:
  con Δt rumoroso oscillava. Sostituita da passo fisso, soglia critica e banda morta, con rientro
  immediato nella zona sincronizzata.
- **Stato persistito in un file JSON** sostituito dalla tabella `consist_state`: un solo writer per
  host, condivisione fra Mac e PC e niente copie da allineare al deploy.
- **Decadimento progressivo della compensazione** scartato in favore del rientro immediato: con
  eventi radi (un passaggio per giro) il decadimento arrivava tardi e lasciava overshoot.
