# Z21-Terminal: un impianto industriale in scala 1:87

Traccia per il talk al Ctrl+Alt Museum. Una sezione per schermata del deck `talks/ctrlalt/deck/`,
nello stesso ordine e con lo stesso titolo, così durante il talk si trova subito il punto giusto.
I dettagli tecnici e le verifiche estese sono in `talks/TECH_TALK_MASTER.md`. La riga
`// in un impianto: ...` in fondo a ogni schermata è il ponte verso il mondo industriale: si può
citare o lasciare al pubblico.

---

## 0 · Copertina: un impianto industriale in scala 1:87

Quattro locomotive, due tracciati, una telecamera. La foto è il plastico vero, sotto il tetto. Se
mostri il teaser, va prima di questa schermata.

## 1 · Il nome

Il nome ha due parti. **Z21** è la centralina digitale Roco che sta tra il computer e i binari: riceve
i comandi dalla rete e li trasforma nel segnale che corre sul tracciato. La foto compare per prima, perché
senza non si capisce di che cosa parla il resto.

**Terminal** ha due motivi. Il primo è letterale: la prima versione era **un
programma da terminale**, un prompt nero e una tastiera per dare corrente o cambiare velocità.
Quando il controllo si è spostato nel browser il nome è rimasto, perché nel frattempo aveva assunto
il suo secondo senso: in ferrovia un terminal è anche **una stazione di testa**, il capolinea dove i
treni arrivano e ripartono.

Partito come un passatempo domestico, questo progetto è diventato presto il mio laboratorio
personale. Per lavoro seguo progetti che collegano macchine vere alla rete: schede e sensori, i protocolli
con cui comunicano, telecamere che riconoscono quello che vedono direttamente sul posto, senza
passare dal cloud, la raccolta dei dati di funzionamento e assistenti AI che li sanno leggere. Volevo
**costruire quell'intero stack da solo**, dal singolo byte mandato su un cavo di rete fino al
modello neurale e al motore di ricerca, su un impianto vero.

Un plastico ferroviario ha inerzia meccanica, attriti che cambiano quando i motori si scaldano,
protocolli binari degli anni Novanta e il rischio concreto che due treni veri si scontrino se il
software sbaglia. È **una linea industriale in scala 1:87** chiusa nell'altra stanza.

## 2 · Il vincolo: niente sensori sul plastico

Il plastico è in scala HO, ha **due tracciati indipendenti** ed è incassato in un armadio: il
tracciato esterno è un anello regolare, quello interno è disegnato a otto. È completo e illuminato,
e non è un banco di lavoro su cui passare cavi volanti.

Nel ferromodellismo classico, per sapere dove si trovano i treni si taglia il binario per creare
tratte isolate, oppure si cablano sensori magnetici e fotocellule sotto le traversine. Un sensore
vero richiederebbe di intervenire sul plastico, e sul mio vorrebbe dire **smontare l'armadio e
rovinare un lavoro finito**. È lo stesso vincolo degli impianti industriali già in esercizio, che
nessuno ti lascia fermare o forare per aggiungere un sensore. **Decido di guardarlo da fuori, con
una telecamera**: una telecamera di rete al posto del sensore che non posso installare.

A questo si è aggiunto un secondo vincolo decisivo: **il plastico sta al piano di sopra, io scrivo
il codice al piano di sotto**. Finché sei davanti all'armadio regoli le distanze a occhio; da un
altro piano l'occhio non c'è più.

## 3 · Il DCC: il binario è un bus

In termini informatici, un binario digitale non è un semplice cavo elettrico: è **un bus di rete**
degli anni Novanta, chiamato DCC. Sulle rotaie viaggiano insieme l'alimentazione
per i motori e un flusso continuo di pacchetti binari in broadcast.

Ogni locomotiva è **un nodo embedded mobile**: una scheda interna a microcontrollore, il decoder,
legge i pacchetti dalle ruote, esegue quelli destinati al suo indirizzo, pilota il motore in PWM e
conserva la propria configurazione in una memoria non volatile a registri numerati, le **CV**
(variabili di configurazione).

Tra il computer e i binari c'è **la centralina digitale Roco, la Z21**. Verso i binari genera il segnale DCC; verso
la rete locale apre la porta **UDP 21105** e aspetta i comandi nel suo protocollo binario (X-Bus).
Invece di passare dall'app ufficiale Roco o da librerie già pronte, **è il mio codice Python sul
computer che costruisce quei pacchetti byte per byte** e li spedisce via rete alla centralina,
ricostruendo i comandi nativi del protocollo, compreso quello che toglie corrente a tutto il plastico
per lo stop di emergenza.

Il primo limite l'ha imposto l'hardware: la Z21 **non ha un comando per leggere le CV di una
locomotiva mentre è sul tracciato**, ma **scriverle in corsa** funziona (si chiama POM, programmazione
sul binario principale). Da questa asimmetria è nata l'architettura del sistema: i valori di partenza
delle CV arrivano una volta sola da un file XML che descrive ogni locomotiva (lo genera JMRI, di
cui parlo nella prossima slide), e si salvano nel
database; ogni volta che si applica una correzione, **la si scrive in corsa sui binari e insieme si
aggiorna il database**, che resta così sempre allineato a quello che c'è dentro la locomotiva.

## 4 · Dal terminale al browser

### Convivere con il passato: da JMRI alla riga di comando

Prima di scrivere il mio codice usavo **JMRI**, il software open source storico scritto in Java:
conosce ogni decoder e conserva l'anagrafica delle locomotive in file XML (il roster), ma la sua
interfaccia web è grigia, lenta e progettata decenni fa. All'inizio volevo solo un'interfaccia di
controllo pulita, lasciando a JMRI l'archivio.

Il primo programma che ho scritto è stato un controller da terminale
capace di convivere sulla stessa rete con JMRI. Funziona ancora molto bene: selezioni la locomotiva
e **con i tasti numerici da 1 a 9 imposti la velocità dal 10 al 90 per cento**, con lo zero il
massimo, e con Shift più una lettera accendi le funzioni da F0 a F28, luci e suoni.

Riesci a governare anche due locomotive in movimento, ma **una alla volta sullo schermo**: selezioni
la prima, imposti la velocità, torni al menu, selezioni la seconda. Davanti al plastico basta; a un
piano di distanza, quel continuo cambio di menu diventa il collo di bottiglia.

### Dal prompt alla sala controllo nel browser

Il passo successivo è stato portare il controllo dal terminale a una dashboard web: **React e Vite
sul frontend, FastAPI sul backend, una WebSocket bidirezionale in mezzo** e uno slider della
velocità con throttling che invia al massimo un pacchetto ogni 200 millisecondi, così
trascinare il dito sullo schermo non intasa la centralina di traffico UDP.

Rispetto al terminale la pagina web mette a disposizione i pannelli multipli fianco a fianco per
ogni locomotiva (cosa che JMRI sul computer faceva già), ma **il vero salto di qualità è stato poter
comandare tutto contemporaneamente da web, da telefono e da tablet, su più dispositivi accesi
insieme**, anche da fuori casa attraverso una rete privata (Tailscale), con ogni schermo che si aggiorna in
tempo reale appena tocchi un comando su un altro. Quando poi ho spostato la mappatura delle funzioni
e le tabelle di velocità dentro il database, **JMRI è uscito dall'uso quotidiano**: oggi lo apro
solo quando aggiungo una locomotiva nuova, per leggerne il decoder e creare la sua scheda XML, che
poi importo nel mio database.

## 5 · Vedere non basta

Finché girava una sola locomotiva per tracciato, il controllo da browser bastava. Il problema
vero è nato mettendo **due treni sullo stesso tracciato**: anche allo stesso passo di velocità
nominale, due motori e due treni reali non vanno mai esattamente alla stessa andatura, e a un piano
di distanza bastano due secondi di ritardo sul video per arrivare al tamponamento.

Il primo tentativo è stato il più ovvio e il più sbagliato: **quattro varianti di motion detection
classico** con OpenCV: confrontare ogni fotogramma con lo sfondo e cercare i pixel che cambiano.
Nessuna ha funzionato. Bastava un cambio di luce nella stanza per far "muovere" mezzo plastico. La telecamera guarda il plastico **in
diagonale**: in prospettiva un treno non è un punto, ma una sagoma allungata di mezzo metro tra
locomotiva e vagoni, e il blocco dei pixel in movimento si sposta continuamente dalla locomotiva
verso i vagoni di coda. Su un tracciato chiuso non serve sapere che "qualcosa si muove": serve
sapere l'istante esatto in cui passa **la testa del treno**, e **quale** locomotiva è.

## 6 · Insegnare a vedere a una macchina

Ho costruito il dataset (la raccolta di immagini annotate da cui il modello impara) registrando i treni che giravano dalla telecamera, estraendo **un
fotogramma ogni dieci** ed etichettando a mano, fotogramma per fotogramma, dove si trovava ogni
locomotiva: un riquadro attorno alla locomotiva e il suo nome. L'ho fatto con **Roboflow**,
un servizio nel browser che gestisce le versioni del
dataset, aiuta a etichettare proponendo i riquadri ed esporta il pacchetto pronto per l'addestramento.

Le classi addestrate sono quattro, e **il nome della classe comincia con l'indirizzo DCC**: `1`,
`5`, `7` e `8`. Quando la rete riconosce una classe che comincia con `7`, il backend ha già l'indirizzo a cui
spedire il comando UDP senza tabelle intermedie (con il vincolo che quell'indirizzo non si può più
cambiare senza riaddestrare il modello).

Il modello è **YOLO in versione nano (`yolov8n`) nella variante OBB (Oriented Bounding Boxes)**.
Quando due treni si incrociano in curva su binari affiancati, due rettangoli dritti si sovrappongono
e confondono il rilevamento; due riquadri ruotati seguono l'inclinazione della locomotiva e restano
ben separati. All'inizio l'avevo quasi scartato perché sulla carta dava punteggi di confidenza più
bassi sulle locomotive lontane; regolati i parametri sul campo, in esercizio reale ha battuto tutti
gli altri modelli.

Addestrato in pochi minuti su Google Colab, in produzione il modello viene compilato per l'hardware
della macchina su cui gira: **TensorRT sulla GPU Nvidia del PC** (circa 3,9 millisecondi a
fotogramma) e **CoreML sul Neural Engine del Mac** (circa 5,2 millisecondi). L'inferenza neurale non
è mai il collo di bottiglia.

## 7 · Misurare il tempo

In prospettiva diagonale, 100 pixel in primo piano e 100 pixel in fondo all'armadio equivalgono
a distanze fisiche diversissime. Per questo ho spostato la misura dallo spazio al tempo, disegnando
sul video i **gate**: traguardi virtuali posizionati sopra il binario. Quando il centro di una
locomotiva entra nel gate, il sistema registra il timestamp.

Il software può accoppiare due treni completi, ognuno con la sua locomotiva e i suoi vagoni, in un
**consist** da tenere sincronizzato. Lo **scarto ($\Delta t$)** è la differenza di tempo tra i loro
passaggi ai traguardi, e si misura in due modi diversi a seconda della geometria del tracciato:

* **Sul tracciato esterno, che è un anello regolare**, i due gate sono opposti e **le due locomotive
  devono restare sincrone su entrambi i gate**: ogni mezzo giro produce una lettura, due per giro a
  ruoli invertiti.
* **Sul tracciato interno, che è un otto**, i gate non possono stare esattamente opposti: **ciascuna
  locomotiva ha il proprio gate dedicato**, e conta soltanto che quando una passa dal suo, anche
  l'altra passi dal suo. Un ritardo significa che hanno impiegato tempi diversi a fare il giro.

Quando lo scarto supera la soglia definita, il sistema applica **una correzione di velocità in più o
in meno** ad una delle due locomotive, e smette di applicarla quando lo scarto rientra in
tolleranza.

## 8 · Dentro il decoder

La compensazione durante la marcia gestisce l'effetto sul momento, ma per risolvere la causa per cui
due locomotive rispondono in modo diverso bisogna tarare la **tabella di velocità** dentro il
decoder: **28 registri (CV 67-94)** che mappano i 126 passi di comando sulla curva reale del
motore.

La dashboard mostra la curva salvata nel database su un grafico interattivo e permette, con un clic,
di scrivere i nuovi valori sul binario in modalità POM mentre il treno è in movimento, aggiornando
contemporaneamente il database e conservando la curva precedente per poterla ripristinare in
qualsiasi momento.

Sopra questo meccanismo c'è la parte che più si avvicina alla **manutenzione predittiva**
industriale: analizza le ultime cinque sessioni con misure vere, pesa di più quella in corso quando ha abbastanza
dati, ignora i dati precedenti all'ultima taratura e, se una locomotiva accumula troppi passaggi fuori tolleranza
a un certo regime, **propone di alzare o abbassare di un punto la CV corrispondente**, rispettando i
limiti del singolo decoder. Io controllo i dati e decido se approvare con un clic.

## 9 · I dati: quello che il plastico racconta

### La telemetria di una piccola flotta

Il sistema salva su database quattro famiglie di eventi strutturati: **gli scarti $\Delta t$**, **le
metriche della visione YOLO** ogni 5 secondi, **i comandi di velocità** (distinguendo i comandi
manuali dagli interventi della compensazione automatica) e **il tempo effettivo di marcia** per la
manutenzione.

Gli eventi sono raccolti dentro **sessioni** che vengono validate solo al primo $\Delta t$ calcolato
(gli avvii senza misure reali vengono ripuliti automaticamente). Per non appesantire il browser
sulle sessioni lunghe, i grafici usano l'algoritmo di riduzione **LTTB**, che comprime migliaia di
punti conservando i picchi.

Con questi dati ho potuto misurare l'effetto concreto della taratura su una locomotiva problematica:
dopo la correzione delle CV, **i passaggi fuori tolleranza sono scesi da circa metà a uno su
sette**.

### Smettere di copiare file: un solo database e una sola configurazione

Per mesi il Mac (sviluppo) e il PC (produzione collegato al plastico) hanno avuto ciascuno il
proprio file SQLite e il proprio `config.json`, costringendomi a copie manuali e facendomi perdere
le modifiche ai gate a ogni aggiornamento del software.

Oggi c'è **un solo database PostgreSQL su un Raspberry Pi 4 sempre acceso**, raggiunto da entrambe
le macchine via Tailscale. All'avvio il backend prende un lock esclusivo sul database: **il primo che parte è l'unico scrittore**, mentre un eventuale secondo
backend passa automaticamente in sola lettura senza toccare le sessioni.

Anche **la configurazione è diventata un singolo documento nel database**: gate, consist,
locomotive e soglie. Il file di configurazione nel progetto oggi serve solo a riempire il database
la prima volta. Sposto un gate sul PC e il Mac lo vede
all'istante, e nessun aggiornamento del codice può più cancellare la calibrazione fatta sul campo.

## 10 · I confini

Tre limiti dichiarati:

1. **Luce e distanza**: in fondo all'armadio o in controluce una locomotiva può sparire per qualche
   frame; il sistema regge bene perché misura spesso e corregge poco.
2. **Solo le quattro classi addestrate**: una locomotiva non addestrata (come la `6`) si guida senza
   problemi dal browser via DCC, ma per la telecamera è invisibile: niente gate, niente scarto,
   niente compensazione.
3. **Assistenza, non sicurezza**: aiuta a mantenere la distanza sotto gli occhi di una persona
   pronta sul pulsante che toglie corrente.

## 11 · Il passo dopo: chiedere al sistema

I grafici della dashboard rispondono benissimo alle domande che hai già previsto. Ma se chiedi in
linguaggio naturale *"perché la locomotiva 7 è sempre in ritardo rispetto alla 8 a media
velocità?"*, nessun grafico da solo ti dà la risposta completa. Un pezzo della risposta è nei
**numeri del database** (che mostrano come il ritardo della 7 sia costante al 60, 70 e 80 per cento
della velocità su tutte le sessioni passate); l'altro pezzo è scritto in **una nota tecnica di
manutenzione**, dove è appuntato che la locomotiva 7 ha un difetto elettrico legato al decoder e al
condensatore.

Nel modellismo è una curiosità; in una fabbrica è la differenza fra risolvere un fermo linea in
dieci minuti o restare fermi mezza giornata aspettando l'unico tecnico che si ricorda di quel
problema. Per questo il progetto gemello `z21-OpenSearch` aggiunge sopra al database condiviso un
modulo di ricerca e diagnosi che **legge i dati senza mai interferire con Z21-Terminal**:

1. **Raccogliere numeri e documenti in un unico motore di ricerca (OpenSearch)**: un servizio legge
   in automatico i nuovi eventi dal database sul Raspberry Pi (senza mai modificarlo) e li copia
   dentro OpenSearch, dove vengono caricati anche i manuali tecnici dei decoder, lo storico delle
   manutenzioni e le note sui guasti.
2. **Cercare contemporaneamente per codice esatto e per significato (ricerca ibrida)**: un database
   tradizionale è ottimo per fare conti sui numeri, ma non sa cercare concetti dentro un manuale.
   OpenSearch unisce due ricerche in una: quella esatta per parola chiave (indispensabile per
   trovare una sigla precisa come `CV67` o `POM`) e quella semantica per significato (che trova una
   nota su una *"perdita di spunto a caldo"* o su un condensatore difettoso anche se nella domanda
   usi parole diverse).
3. **Un assistente AI che incrocia lo storico con i manuali**: invece di generare risposte a caso,
   l'assistente usa quattro funzioni dedicate (collegate tramite lo standard MCP) per interrogare i
   dati: controlla nelle sessioni passate a quali regimi la locomotiva 7 accumula ritardo, recupera
   dai documenti tecnici la nota sul difetto elettrico e mette insieme la diagnosi spiegando il
   perché con le fonti alla mano.
4. **Un filtro di sicurezza prima di qualsiasi modifica alle CV**: se dall'analisi emerge una
   proposta di ritocco dei 28 registri di velocità, prima di mostrarla all'operatore interviene un
   modello di verifica che controlla i limiti fisici del decoder e le note di manutenzione. Nel caso
   della locomotiva 7, rileva che la causa è un problema elettrico hardware e non una curva tarata
   male: blocca quindi la proposta di scrittura sulle CV e mostra solo una simulazione della modifica,
   lasciando sempre all'operatore la decisione finale.

## 12 · Capolinea: Stazione BiancAlice

Cominciato per gioco: computer vision, telemetria, manutenzione predittiva, un agente AI che dà
consigli. La cassetta degli attrezzi di una fabbrica moderna, in scala 1:87.

Un trenino in un armadio diventa così una dimostrazione completa, dal singolo pacchetto
UDP mandato sui binari fino alla diagnosi assistita sui manuali tecnici, di come si governa una
flotta IoT industriale.

Il viaggio del deck arriva qui, al binario 1 della stazione BiancAlice, e chiude il gioco di parole
della prima schermata: il terminale da cui tutto è partito è anche un capolinea. Poi il QR del
repository.

---

## Glossario

**DCC**: lo standard digitale che trasmette sulle rotaie sia l'alimentazione sia i pacchetti di
comando indirizzati alle locomotive.

**Decoder**: il microcontrollore a bordo della locomotiva che legge il segnale DCC dalle ruote e
pilota motore, luci e suoni.

**CV**: i registri numerati di memoria non volatile dentro il decoder (tra cui i 28 punti della
tabella di velocità, CV 67-94).

**POM**: la scrittura in corsa di un registro CV direttamente sul binario principale mentre il treno
è in movimento.

**Consist**: due treni distinti (ciascuno con locomotiva e vagoni) accoppiati nel software per
viaggiare sincronizzati sullo stesso tracciato.

**Gate**: traguardo virtuale disegnato sul video per registrare l'istante di passaggio di una
locomotiva senza sensori fisici sul binario.

**Scarto ($\Delta t$)**: la differenza di tempo fra il passaggio delle due locomotive di un consist
sui rispettivi gate.

**Z21 e X-Bus**: la centralina digitale Roco e il protocollo binario su UDP (porta 21105) con cui il
software la comanda.

**JMRI**: il software storico usato qui solo quando aggiungo una locomotiva nuova, per leggerne il
decoder e creare la sua scheda XML da importare nel database.

**YOLO OBB, TensorRT e CoreML**: la rete neurale a riquadri ruotati e i due motori compilati per la
GPU Nvidia del PC e il Neural Engine del Mac.

**LTTB**: l'algoritmo che riduce i punti dei grafici lunghi conservando i picchi della curva.

**MCP**: il protocollo che espone all'agente un insieme controllato di strumenti per interrogare
OpenSearch e il database senza accesso diretto all'impianto.
