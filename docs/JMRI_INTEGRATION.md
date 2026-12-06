# JMRI Integration

Che rapporto c'è fra z21-Terminal e JMRI: chi possiede cosa, e cosa serve ancora di JMRI.

## Cosa è già indipendente

- **Speed table CV67-94**: sta nel database Postgres (`locomotive_speed_table`), editabile
  dalla web UI.
- **Gestione consist CV19**: il toggle Virtual/DCC Mode scrive CV19 da solo.
- **Metadati locomotive**: nome, decoder, colore, profili CV nella configurazione salvata.
- **Configurazione dei consist**: lead e rear nella configurazione salvata; la modalità
  operativa sta nella tabella `consist_state`, che è la riga che legge il percorso della
  velocità.
- **CRUD dei consist**: creazione, modifica, cancellazione dalla web UI.
- **Controller da terminale**: `scripts/z21_controller.py` legge locomotive, etichette
  funzione e consist dalla configurazione salvata, e la modalità da `consist_state`. Non
  apre mai i file JMRI.

## Cosa resta a JMRI

- **Creare una locomotiva nuova**: si fa in DecoderPro (indirizzo DCC, decoder, CV), poi
  `scripts/utils/import_single_locomotive.py` la porta nella configurazione salvata e nella
  speed table. Non è una lettura a runtime: dopo lo script si ricarica il roster dalla
  dashboard (`POST /api/reload-roster`).
- **Reimportare CV67-94**: `POST /api/speed-table/reimport/{consist_id}` legge l'XML del
  roster JMRI, quindi è un'operazione da Mac; sul PC il roster non c'è e risponde 404 con un
  messaggio che spiega perché.

Le etichette funzione F0-F28 stanno nella configurazione salvata
(`locomotives[address]['functions']`): non sono più lette dal roster, né dalla dashboard né
dal CLI.

JMRI serve solo al setup iniziale di una locomotiva, mai durante l'uso quotidiano.

## Coesistenza

- La dashboard non richiede JMRI acceso: il roster arriva dalla configurazione salvata, e
  gli XML JMRI sono solo il fallback quando quella non ha locomotive. Il CLI non ha
  fallback: senza database si ferma, perché il seed comanda indirizzi sbagliati.
- I due possono girare insieme: entrambi parlano alla Z21 via LAN (UDP 21105) e vince
  l'ultimo comando inviato.
- Eventuali conflitti si risolvono riavviando Z21 o JMRI.
- **Polling**: con un browser collegato la dashboard rilegge le funzioni dalla Z21 ogni 2 s,
  quindi un tasto premuto su JMRI o sul CLI compare da solo entro quel tempo. Gira solo se
  c'è un client, si ferma se la Z21 non risponde, e non parte nel 1,5 s dopo un comando
  mandato da noi. La corrente è già letta ogni 500 ms.
- Velocità e direzione: meglio comandarle da un posto solo, Python oppure JMRI, non da
  entrambi insieme.

## Complementarità

| Funzionalità | JMRI | z21-Terminal |
|---|---|---|
| Configurazione decoder (CV) | DecoderPro | speed table CV67-94 |
| Gestione consist (CV19) | DecoderPro | toggle Virtual/DCC Mode |
| Programming track | sì | no, futuro |
| Gestione roster e consist | sì | CRUD dei consist |
| Controllo locomotive | throttle UI | controller da terminale + dashboard |
| Scripting | Jython | Python 3 |
| Funzioni F0-F28 | sì | sì |
| Etichette funzioni | XML roster | configurazione salvata |

## File JMRI

- roster: `/Users/<utente>/Library/Preferences/JMRI/<layout>.jmri/roster/`
- un XML per locomotiva, con le CV configurate, nome file `Nome_Locomotiva.xml`, backup
  `*.xml.bak`

Nota: la cartella del layout cambia da installazione a installazione, quindi il percorso
esatto va letto dalla configurazione di JMRI, non da questo documento.

## L'API HTTP di JMRI: perché non la usiamo

L'API REST di JMRI è stata provata: roster, roster entry, power, consist e system
connections rispondono su `http://localhost:12080/json/...`. Ma il throttle richiede
WebSocket e la lettura/scrittura delle CV non è esposta in modo standard, quindi non copre
quello che serve. Da qui la scelta di parlare direttamente il protocollo Z21 LAN, che è la
via usata e testata, e di leggere gli XML per il solo setup.

Resta non provato il protocollo WiThrottle (porta 12090): non serve oggi, la dashboard
controlla già la Z21.

## Decisions and dead ends

- **Leggere gli XML invece dell'API HTTP**: gli XML ci sono sempre, anche con JMRI spento;
  l'API no.
- **Throttle via JMRI REST: scartato**. Richiede WebSocket, quindi il controllo passa
  direttamente dalla Z21.
- **CV read/write via JMRI REST: scartato**. Non c'è un endpoint standard, e il protocollo
  Z21 in POM funziona già (con i limiti dell'hardware, `docs/Z21_PROTOCOL.md`).
- **Una locomotiva nuova è ancora un'operazione da DecoderPro**: automatizzarla richiederebbe
  di leggere le CV, che la Z21 White non permette in modo diretto.
