# Z21 LAN Protocol

Il protocollo Z21 LAN (UDP) come lo usiamo qui. La libreria è `scripts/z21.py`.

L'indirizzo IP e la porta della Z21 non sono fissi in questo documento: stanno nella
configurazione salvata (`z21.host`, `z21.port`), modificabili dalla dashboard, con
`192.168.1.111:21105` come fallback nel codice. Porta di default 21105/UDP.

Le note qui sotto sono state misurate su una **Z21 White** (hardware type `0x0203`); le
limitazioni di quella versione sono segnalate dove contano.

## Comportamento dell'hardware

### Track power all'accensione

La Z21 riporta sempre **track power ON** quando si accende, qualunque fosse lo stato prima.
L'applicazione lo gestisce senza sorprese: il backend rileva lo stato reale con l'health
check, badge e pulsante lo riflettono, e le locomotive non ripartono perché la velocità nel
backend resta 0. È il default sicuro del produttore.

### Health check

Il backend sonda la Z21 ogni 5 secondi. Una singola mancata risposta non significa offline:
servono **due fallimenti consecutivi** prima di dichiararla offline, altrimenti un timeout
isolato faceva lampeggiare il badge (e il grace period evita di riaprire la connessione per
un pacchetto perso). Un successo azzera il contatore. Il tempo di rilevamento è quindi
doppio rispetto all'intervallo.

## Formato dei pacchetti

- lunghezza e header in little endian
- header `0x0040` per il tunnel X-Bus (comandi XpressNet)
- XOR come checksum per i comandi XpressNet

## Timeout

- comandi info: risposta immediata
- comandi di movimento: nessuna risposta (fire and forget)
- timeout di default 2 s; poi è un parametro per chiamata: 1 s per un comando, 0,25 s per il
  polling, dove una lettura lenta non deve fermare il ciclo

## Comandi LAN implementati

1. `LAN_GET_SERIAL_NUMBER` (0x10): serial number
2. `LAN_GET_HWINFO` (0x1A): hardware e firmware
3. `LAN_GET_STATUS` (0x85): stato sistema e telemetria (vedi `docs/MOTOR_LOAD_MONITORING.md`)
4. `LAN_X_GET_LOCO_INFO` (X-Bus 0xE3 0xF0): stato completo di una locomotiva
5. `LAN_X_SET_LOCO_DRIVE` (X-Bus 0xE4 0x13): movimento
6. `LAN_X_SET_LOCO_FUNCTION` (X-Bus 0xE4 0x20-0x28): funzioni F0-F28
7. `LAN_X_SET_STOP` (X-Bus 0x80 0x80): emergency stop
8. `LAN_X_SET_TRACK_POWER` (X-Bus 0x21 0x80/0x81): power on/off

## Lettura dello stato di una locomotiva (0xE3 0xF0)

Richiesta:

```
[0xE3] [0xF0] [MSB addr] [LSB addr] [XOR]
```

Risposta (misurata: indirizzo 5, velocità 0, avanti):

```
ef 00 05 04 80 00 00 00 00 00 00 00 00 00 00 00 6e
[0xEF] [addr MSB] [addr LSB] [0x04] [speed/dir] [F0-F4] [F5-F12] [F13-F20] [F21-F28] ... [XOR]
```

Il parsing è bit per bit su tutte le 29 funzioni ed è la base della sincronizzazione dello
stato dei controller.

Due trappole, entrambe già risolte nella libreria:

- **L'indirizzo va confrontato** con quello richiesto (`[1] & 0x3F` alto, `[2]` basso). Una
  risposta arrivata dopo un timeout appartiene alla richiesta precedente, e senza il
  confronto viene letta come se fosse di questa locomotiva.
- **Il socket va svuotato prima di ogni invio** (`_send_packet` chiama `_drain_socket`),
  altrimenti una risposta scaduta viene presa per quella di un'altra chiamata, anche dal
  controllo della corrente.

`_receive_packet` rimette il timeout com'era dopo ogni lettura, così un chiamante non eredita
il timeout del precedente.

## Controllo del movimento (0xE4 0x13)

```
[0xE4] [0x13] [MSB] [LSB] [speed/dir] [XOR]
```

Bit 7 del byte speed = direzione (1 avanti, 0 indietro), bit 0-6 = velocità 0-126.

## Controllo delle funzioni (0xE4 0x20-0x28)

| Gruppo | Funzioni | Subheader |
|---|---|---|
| 1 | F0-F4 | 0x20 |
| 2 | F5-F8 | 0x21 |
| 3 | F9-F12 | 0x22 |
| 4 | F13-F20 | 0x23 |
| 5 | F21-F28 | 0x28 |

La Z21 non risponde con un ACK: il comando è fire and forget.

**Trappola**: ogni comando manda lo stato completo del gruppo, non il singolo bit. Un byte
costruito da una memoria vecchia spegne le altre funzioni dello stesso gruppo, quindi prima
di inviare va letto lo stato dalla stazione (`z21_manager._current_functions`). Senza, un F1
acceso da un altro throttle (CLI, JMRI) si spegne premendo F0 sulla dashboard.

## Emergency stop e track power

- `0x80 0x80` ferma tutte le locomotive
- `0x21 0x80` power off, `0x21 0x81` power on

## Comportamento delle locomotive in consist

- Una locomotiva in consist **non risponde** ai comandi al suo indirizzo individuale: è il
  comportamento DCC standard, non un guasto.
- Un consist **risponde** al suo indirizzo virtuale e muove insieme le locomotive che ne
  fanno parte.

Quale consist contiene quali locomotive è una impostazione, non un fatto del protocollo:
sta nella configurazione salvata (`consists`), modificabile dalla dashboard. Qui interessa
solo il meccanismo.

## Coesistenza con JMRI

JMRI e il controllo Z21 diretto possono girare insieme: entrambi parlano alla Z21 via UDP
sulla stessa porta. Se due throttle comandano la stessa locomotiva vince l'ultimo comando
inviato. In caso di interferenze strane, riavviare Z21 o JMRI le fa sparire.

## Operations mode (POM)

**CV write** (0xE6 0x30):

```
[0xE6] [0x30] [addr] [EC|cv_msb] [cv_lsb] [value] [xor]
```

La Z21 non manda un ACK per il successo, solo l'errore `0x61`: si aspetta 500 ms e il
silenzio vale come successo. Funziona su decoder ESU e su Hornby TXS.

**CV read** (0xE6 0x30 con trucco verify):

```
[0xE6] [0x30] [addr] [E4|cv_msb] [cv_lsb] [0x00] [xor]
```

Risposta: `[0x64] [0x14] [addr_msb] [addr_lsb] [VALUE] [xor]`.

Due limiti dell'hardware:

- Funziona solo su decoder ESU, non su Hornby TXS.
- **La Z21 White non supporta la lettura CV standard**, solo questo trucco verify: il
  protocollo non offre una lettura diretta. Sul PC questo significa che un reimport della
  speed table dal roster JMRI (`POST /api/speed-table/reimport/{consist_id}`) è
  un'operazione da Mac.

Lo stesso limite hardware chiude la strada al telemetria per locomotiva: la Z21 White non
espone RailCom Plus via LAN (`docs/MOTOR_LOAD_MONITORING.md`).

## Decisions and dead ends

- **Una sola connessione UDP alla Z21**: la libreria è sincrona, un comando per volta con i
  suoi timeout; lettura dello stato, telemetria e comandi condividono lo stesso socket.
- **Il polling delle funzioni parte solo con un browser collegato**: senza client non c'è
  nessuno da aggiornare e il traffico verso la Z21 è inutile.
- **RailCom Plus via LAN sulla Z21 White: non esiste**. Verificato empiricamente con RailCom
  abilitato sul decoder (CV29, CV106) e monitoraggio per 60 s: zero pacchetti `0x0088`.
  Servirebbe una Z21 Black o Pro.
