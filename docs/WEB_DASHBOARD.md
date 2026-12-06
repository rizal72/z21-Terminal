# Web Dashboard

Dashboard mobile-first per il controllo delle locomotive via protocollo Z21 LAN. Il PC
serve tutto dalla porta 8000 in produzione; il Mac tiene Vite e backend separati in
sviluppo. L'esposizione in HTTPS e il deploy sono in `docs/GPU_DEPLOYMENT.md`.

## Avvio in sviluppo

```bash
z21              # backend (8000) e Vite (5173) in due pane tmux
z21-backend      # solo backend
z21-frontend     # solo Vite
z21-kill         # chiude la sessione
z21-terminal     # controller CLI
```

Gli alias stanno in `~/.bash_aliases`. `z21` crea una sessione tmux (`z21`) con backend
sopra e frontend sotto: `Ctrl-b d` stacca, `z21` riaggancia, `z21-kill` chiude. Funziona
in qualunque terminale, Ghostty compreso, perché non dipende da iTerm2.

Indirizzi: `http://localhost:5173` in locale, `http://<ip-lan>:5173` da iPad o telefono.

## Sviluppo e riavvii

- Frontend (`.jsx`, `.css`): Vite HMR aggiorna da solo, nessun riavvio.
- Backend (`.py`): serve riavviare il backend; HMR non lo tocca.

Con `--reload` attivo e un video viewer aperto il reload si blocca su "Waiting for
connections to close", perché lo stream MJPEG non chiude mai: il backend va spento e
riacceso a mano. Spegnendolo si perde la sessione aperta senza Δt.

## Stack

Frontend: Vite, React 18, Tailwind CSS 3.4, font Outfit (display), Manrope (body),
JetBrains Mono (numeri). Backend: FastAPI, WebSocket, Uvicorn, la libreria Z21 del
progetto per il protocollo.

Tailwind è fermo alla 3.4: la 4 (plugin `@tailwindcss/postcss`) non funzionava con questa
configurazione e la 3.4 basta.

## Perché la porta del backend resta 8000

2026-11-09. L'unica ragione per spostarla era la riga di 404 che la discovery di vLLM
lascia nel log sondando `127.0.0.1:8000`; la regola che tiene spenta quella discovery la
neutralizza, quindi non c'è un problema funzionale.

Costo misurato di uno spostamento: sette punti tra codice e config (`App.jsx` costruisce
gli URL a mano, i tre proxy di `vite.config.js`, `start-backend.ps1`,
`scripts/pc/z21-profile.ps1`, `backend/main.py` e `backend/tracking_daemon.py`), due righe
in `~/.bash_aliases`, una regola firewall sul PC, quattro mapping `tailscale serve` (due sul
PC, due sul Mac), più PWA e segnalibri legati all'origine `:8000`.

Si riapre solo se un servizio vero contende la porta. In quel caso il lavoro è il refactor a
sorgente unica (porta nella configurazione salvata, letta da backend, Vite e alias, con
`App.jsx` che deriva l'origine da `window.location`), non la sostituzione del numero in
sette posti.

## Struttura

```
backend/    main.py, z21_manager.py, routers/, services/, websocket_handlers/, tracking/
web/src/    App.jsx, components/, hooks/useWebSocket.js, index.css
```

`App.jsx` è il componente principale con il layout dei controller; `ConsistController.jsx`
controlla un consist; `useWebSocket.js` tiene la connessione e la riconnessione.

## Controllo

- velocità 0-126 con slider touch (thumb 48 px) e direzione avanti/indietro
- F0-F28 con stato ON/OFF; F0 va a lead e rear, F1-F28 solo al lead
- funzioni lockable e momentanee (auto-rilascio dopo 800 ms)
- emergency stop (power on/off della pista)
- sync iniziale dello stato dalla Z21 e broadcast a tutti i client connessi
- auto-reconnect con backoff esponenziale

Lo stato delle funzioni mostrato al reload viene dal backend, non da una copia locale: il
backend lo rilegge dalla Z21 ogni 2 s finché c'è un browser aperto, quindi una funzione
premuta da un altro throttle compare da sola entro quel tempo (dettagli in
`docs/JMRI_INTEGRATION.md`).

## Selettore locomotive

Le locomotive e i consist si scelgono da un unico controllo che mostra l'immagine, il nome
e un chevron; su telefono la lista diventa uno sheet a schermo intero. Il `<select>` nativo è
sparito da ogni selettore, perché un `<option>` può contenere solo testo. Componenti e
asset: `docs/LOCO_IMAGES.md`.

## Gate Editor

Si apre con il tasto E o dal toolbar. I gate si trascinano per il centro, si ruotano dalla
maniglia sopra e si ridimensionano dai quattro angoli (l'angolo opposto resta fermo, il
calcolo dello spostamento tiene conto della rotazione, dimensione minima 20 px). Lo spazio
coordinate è quello della camera (1280x720, allineato al tracking YOLO) e le dimensioni del
video escludono le barre del letterbox. Il salvataggio scrive nel database, nessun file. Solo
desktop e tablet: nascosto sotto i 768 px. Componente: `web/src/components/GateEditor.jsx`.

## Video

- toolbar con pulsanti descrittivi: "Δt Panel", "Debug", "Edit", "Audio"
- "Audio" accende il microfono della camera, spento a ogni caricamento della pagina
  (`docs/REMOTE_VIDEO.md`, "Camera audio")
- altezza immagine limitata al 70% del viewport (`maxHeight: 70vh`), così sta nello schermo
  insieme all'header; una finestra più alta, per esempio a schermo intero senza toolbar del
  browser, la mostra più grande
- toggle Debug (tasto D) sincronizzato col backend: il backend è la fonte di verità, così non
  si desincronizza

## Design "Control Room Noir"

Palette in `tailwind.config.js`: `control-black` `#0a0a0a` sfondo, `control-dark` `#1a1a1a`
pannelli, `control-grey` `#2a2a2a` bordi, `signal-amber` `#ff9500` accento, `signal-red`
`#e63946` pericolo, `signal-green` `#06d6a0` stato attivo, `track-steel` `#64748b` testo
secondario. Texture a grana sui pannelli, glow sugli indicatori amber, target touch da 48 px,
fade-in scaglionato.

### Scrollbar

`::-webkit-scrollbar` in `web/src/index.css` è l'implementazione principale, non un
fallback: 8 px, thumb `track-steel`, hover `signal-amber`. Contrasto misurato: 3.66:1 su
`control-dark`, 4.16:1 su `control-black`, 7.92:1 in hover (WCAG 1.4.11).

Le proprietà standard `scrollbar-color` / `scrollbar-width` sono state misurate e scartate
(2026-11-14, Chromium 152, non provate su Safari): basta `scrollbar-color` perché le regole
WebKit vengano ignorate e la barra torni quella overlay di macOS (gutter 0, visibile solo
mentre si scorre, niente hover), e `scrollbar-width` accetta solo `auto | thin | none`,
quindi gli 8 px non sono dichiarabili. Per lo stesso motivo `html { overflow-y: scroll }`
resta: è ciò che tiene fermo il layout quando una modale blocca il body.

Da riaprire solo se un browser smette di supportare `::-webkit-scrollbar`: la barra torna
quella nativa, senza guasti.

## Trappole risolte

- **Safari Mac non anima con `transition-all` se shadow e animation spariscono**: togliere
  `shadow-lg` e `animate-glow` da `.status-indicator` faceva saltare la transizione (ritardo
  di ~1 s e poi scatto), mentre Chrome e Safari iOS non ne soffrivano. Fix: tenere sempre
  `shadow-lg` sull'elemento e `animate-glow` sul suo stato `.on`. Anche se i valori non
  cambiano, devono essere presenti.
- **Overflow orizzontale su iPhone 13 mini**: la causa era il `<select>` con opzioni lunghe
  ("Consist 10: ...") che allargava il contenuto oltre il viewport, non il layout generale.
  Fix: `overflow-hidden` sul contenitore flex, `min-w-0` e `max-w-full` sul select,
  `text-ellipsis` e `width: 100%`. Il `transform: scale(0.6)` che c'era prima mascherava il
  sintomo.
- **Testo delle scorciatoie che sbordava**: un unico blocco di testo sostituito da chunk
  `whitespace-nowrap` dentro un `flex-wrap`.

## Decisions and dead ends

- **Due controller affiancati (consist 10 e 11)** invece di un selettore unico: è il caso
  d'uso reale, iPad su un consist e telefono sull'altro, e il layout dual resta.
- **Stato funzioni letto dal backend, non dal client**: l'alternativa, una copia locale,
  tornava OFF al reload e si desincronizzava fra dispositivi.
- **Funzioni al consist, non alla locomotiva**: F0 a lead e rear, F1-F28 al lead. Spiegazione
  e perché in `docs/CONSISTS.md`.
- **`scale(0.6)` per far stare il layout su iPhone**: scartato. Trattava il sintomo (il
  dropdown), non la causa.
- **`overflow-x: hidden` sul container**: scartato, nascondeva l'overflow ma rompeva
  l'header sticky.
- **Padding ridotto e `max-w-full`/`min-w-0` sparsi**: senza effetto, perché il container
  era comunque largo 166%.
- **Margin negativi in percentuale**: non compensano lo spazio fantasma di un `transform`.
- **Deploy del frontend**: richiede sempre `npm run build` sul PC, perché `dist/` non è mai
  in git (`docs/GPU_DEPLOYMENT.md`).
- **`tailscale serve`** espone la dashboard in HTTPS; frontend e WebSocket su porte diverse
  (`docs/GPU_DEPLOYMENT.md`).

## Dashboard o JMRI

Le due cose sono complementari, non alternative. JMRI/DecoderPro per la configurazione
(programming track, CV, creazione di una locomotiva); la dashboard per l'uso quotidiano
(controllo, automazioni, vista mobile). La dashboard non richiede JMRI acceso: legge la
configurazione salvata. Dettagli: `docs/JMRI_INTEGRATION.md`.
