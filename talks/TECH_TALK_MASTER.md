# Z21-Terminal: un impianto industriale in scala 1:87

Materiale di riferimento e racconto del progetto. Questo documento ricostruisce la storia e
l'architettura di Z21-Terminal dal primo script a oggi: serve a me come memoria tecnica, serve come
matrice per le slide, ed è scritto con il passo di un articolo per poter essere letto da chi ama il
software e l'hardware anche senza sapere nulla di ferromodellismo.
La documentazione del progetto e la cronologia delle modifiche al codice danno l'ordine degli
eventi; dove un documento vecchio e il codice non coincidono, vale sempre quello che fa il codice
oggi.

---

## 1. Il terminale, il capolinea e il banco di prova

Z21-Terminal si chiama così per due motivi, e il secondo è arrivato strada facendo.

Il primo motivo è letterale. La prima versione del progetto era una finestra nera del terminale: un
prompt testuale, l'indirizzo di una locomotiva, e le dita sulla tastiera per dare corrente o
cambiare velocità. Quando il controllo da riga di comando è stato superato da una sala controllo nel
browser, il nome avrebbe dovuto invecchiare. Invece è rimasto, perché nel frattempo aveva preso il
suo secondo significato: in ferrovia un terminal è anche una stazione di testa, il capolinea dove i
treni convergono, si fermano e ripartono.

Partito come un passatempo domestico, però, questo progetto è diventato presto qualcos'altro.
Nel lavoro quotidiano seguo progetti che collegano macchine vere alla rete: schede e sensori con il
loro firmware, i protocolli con cui comunicano, telecamere che riconoscono quello che vedono
direttamente sul posto, senza passare dal cloud, la raccolta dei dati di funzionamento e assistenti
AI che li sanno leggere.
Volevo costruire e toccare con mano l'intero stack, da solo, dall'inizio alla fine: dal singolo
byte spedito su un cavo di rete fino al modello neurale e al motore di ricerca, senza scatole nere
in mezzo.

Un plastico ferroviario si è dimostrato il banco di prova perfetto. Ha l'inerzia meccanica, gli
attriti che cambiano a caldo, i protocolli binari degli anni Novanta, la latenza di rete e il
rischio concreto che due oggetti reali si scontrino se il software sbaglia un calcolo. Non è una
simulazione sullo schermo: è un impianto fisico in scala 1:87 che risponde alle stesse leggi di una
linea industriale, con il vantaggio che sta nell'altra stanza.

## 2. Un impianto che non si può toccare

Il plastico è costruito in scala HO, ha due tracciati indipendenti ed è incassato in un armadio.
Il tracciato esterno è un anello regolare; quello interno è disegnato a otto, un dettaglio
geometrico che più avanti cambierà il modo stesso di misurare il tempo. Il plastico è completo e
illuminato. Non è un banco di lavoro aperto su cui passare cavi volanti.

Per questo l'architettura del sistema non è nata da una preferenza tecnologica, ma da un vincolo
fisico.

Chiunque automatizzi un plastico ferroviario sa come si fa di solito: si interrompe una rotaia per
creare una tratta isolata che sente l'assorbimento di corrente, oppure si nasconde un contatto
magnetico o una barriera ottica tra le traversine. È una soluzione solida, collaudata da decenni. Ma
richiede di intervenire sull'impianto: tagliare il metallo, forare il legno, tirare fili sotto il
paesaggio e poi ricostruire la massicciata. Un sensore vero richiederebbe di intervenire sul plastico,
e sul mio avrebbe significato smontare l'armadio e rovinare un lavoro finito.

In ingegneria industriale è il classico problema degli impianti già in esercizio, quelli che nessuno
ti lascia fermare o bucare per aggiungere un sensore nuovo. La domanda, quindi, si è ribaltata
subito: come faccio a sapere dove si trova ogni treno e a che velocità viaggia senza toccare un solo
millimetro di binario. Ho deciso di guardarlo da fuori, con una telecamera: una telecamera di rete al
posto del sensore che non posso installare.

A quel primo vincolo se ne è sommato più tardi un secondo, che ha reso indispensabile tutto il
resto: il plastico sta al piano di sopra, mentre io scrivo il codice al piano di sotto. Finché
resti davanti all'armadio, il sistema di controllo sei tu: guardi i treni, percepisci se uno sta
recuperando sull'altro, correggi a occhio. Quando scendi le scale, l'occhio non c'è più.

## 3. Il binario come bus di rete e la centralina Z21

Per capire come un programma in Python arrivi a muovere un motore elettrico a un piano di distanza,
bisogna guardare il ferromodellismo digitale in termini informatici.

Un binario digitale non è un semplice cavo di alimentazione dove più tensione significa più
velocità. È un bus di comunicazione a onde convogliate progettato negli anni Novanta, chiamato DCC.
Sulle due rotaie di metallo viaggiano contemporaneamente l'energia elettrica che alimenta i motori e
un flusso continuo di pacchetti binari trasmessi in broadcast. La tensione sul binario si inverte ad
alta frequenza, e la durata delle semionde codifica gli zeri e gli uno.

Ogni locomotiva è, a tutti gli effetti, un nodo embedded mobile. Raccoglie la corrente dalle ruote
e la passa a una piccola scheda elettronica interna, il decoder. Il microcontrollore del decoder
decodifica i pacchetti che passano sotto le ruote, scarta quelli destinati ad altri indirizzi ed
esegue quelli che portano il suo numero: regola il motore in PWM, accende i fari, attiva un
generatore sonoro. Dentro la sua memoria non volatile conserva una serie di registri numerati da un
byte ciascuno, che nel gergo ferroviario si chiamano CV, le variabili di configurazione: lì dentro
sono scritti l'indirizzo della macchina, l'inerzia in accelerazione, la velocità massima e la curva
di risposta del motore.

Tra il computer e le rotaie c'è la centralina che fa da ponte: la centralina digitale Roco, la Z21.
La mia è il modello base, quello che oggi si vende come Z21 Start: revisione hardware `0x0203`, la
cosiddetta White Edition. Esiste un modello superiore, di colore nero, più costoso e dotato di un
binario di programmazione dedicato e di porte aggiuntive, ma per governare il traffico non serviva.

La Z21 ha due interfacce. Verso il plastico genera il segnale elettrico DCC sui binari; verso la
rete locale espone una porta UDP, la 21105, su cui accetta comandi binari incapsulati secondo lo
standard X-Bus, chiusi da un byte di controllo calcolato in XOR. Chiunque sappia impacchettare quei
pochi byte nella sequenza giusta e spedirli in UDP ha già preso il comando di un treno.

Il mio codice Python sul computer parla direttamente con la centralina usando quel protocollo
binario. Invece di passare dall'applicazione ufficiale Roco o da librerie intermedie, costruisce i
pacchetti byte per byte, li spedisce sul socket UDP alla Z21, ascolta le sue risposte di stato e
mantiene vivo il collegamento. Con quel canale diretto il software legge velocità e direzione di ogni
locomotiva, commuta le singole funzioni di bordo e può togliere corrente all'intero impianto con un
solo pacchetto: lo stop di emergenza non è un artificio dell'interfaccia grafica, è un'istruzione
nativa della centralina.

Il contatto diretto con l'hardware mi ha insegnato subito anche la prima regola di tutto il progetto:
la Z21 non ha un comando di **lettura** diretto delle CV mentre la locomotiva si trova sul
tracciato di marcia, e tutto quello che sa fare è mandare un valore e farsi confermare se è quello
giusto. Con i decoder ESU basta a ricostruire la curva a tentativi; con il **decoder Hornby della
locomotiva 7** no, perché quel decoder non risponde affatto alla lettura in corsa e l'unica strada
resta l'app Bluetooth della Hornby o il binario di programmazione. La **scrittura** in corsa, che
il protocollo chiama POM (Programming on the Main), funziona invece alla perfezione: puoi riscrivere
un registro nella memoria della locomotiva mentre sta viaggiando, e il motore cambia comportamento
all'istante.

Quel limite asimmetrico, cieco in lettura ma aperto in scrittura, ha disegnato l'architettura che
uso ancora oggi: i valori iniziali dei registri si leggono una volta sola dal file XML sul computer
e si salvano nel database; ogni volta che si modifica un valore, lo si scrive in corsa sui binari e
contemporaneamente si risincronizza il database, che resta così l'unica copia fedele di ciò che è
scritto nella memoria della locomotiva.

## 4. Convivere con il passato: da JMRI alla riga di comando

Prima di scrivere la prima riga di codice, il plastico lo governavo con JMRI, Java Model Railroad
Interface. È il software open source storico di riferimento nel ferromodellismo: un programma
enorme, scritto in Java, che conosce centinaia di modelli di decoder, conserva l'anagrafica completa
delle locomotive in file XML (il cosiddetto roster) e permette di aprire a schermo dei telecomandi
virtuali per guidare a mano.

JMRI ha anche un modulo web, ma guardarlo oggi fa venire voglia di chiudere il browser: pagine
grigie, latenza percepibile, un'interfaccia disegnata decenni fa per esporre ogni singola opzione
possibile invece che per essere usata con naturalezza. L'idea iniziale non aveva nulla di
ambizioso. Non volevo sostituire JMRI; volevo costruirmi un pannello di comando pulito, lasciando a
lui l'archivio delle locomotive e il lavoro sporco.

`scripts/z21_controller.py` è il primo programma vero del progetto: un controller interattivo da
terminale, che per quello che deve fare funziona benissimo. Selezioni una locomotiva dall'elenco e
hai tutto il quadro dei comandi sotto gli occhi: i tasti numerici da 1 a 9 impostano subito la
velocità a scatti del 10 per cento, lo zero la porta al massimo, due tasti ritoccano la velocità di
5 passi in più o in meno, un tasto apre il menu delle funzioni da F0 a F28 per luci e suoni, e un
altro taglia l'alimentazione ai binari.

Quel piccolo controller ha due qualità decisive. La prima è che convive senza problemi con JMRI
sulla stessa rete e sulla stessa centralina: puoi tenere aperti entrambi mentre fai le prove. La
seconda è che è ancora lì, dentro la cartella degli script, pronto all'uso quando vuoi muovere una
macchina al volo senza accendere lo stack web.

Ha però il limite strutturale di ogni interfaccia a singolo prompt. Con i tasti numerici riesci a
governare anche due locomotive in contemporanea sui binari, ma una alla volta sullo schermo: ne
selezioni una, batti il numero della velocità, esci dal menu, selezioni la seconda, regoli anche
lei. Finché sei in piedi davanti al plastico, quel cambio di contesto dura due secondi e non pesa.
Quando i treni in movimento aumentano e tu non sei nella stanza, dover tornare indietro di un menu
per rallentare il secondo treno è esattamente il punto in cui il terminale non basta più.

## 5. Dal prompt alla sala controllo nel browser

Il passo successivo è stato portare il controllo dal terminale a una dashboard web, ed è stato il
momento in cui il progetto ha cambiato natura.

Sul frontend c'è un'applicazione React costruita con Vite, sul backend un server asincrono in
FastAPI, e tra i due una connessione WebSocket bidirezionale che invia in tempo reale gli
aggiornamenti di stato a tutti gli schermi collegati senza costringerli a interrogare il server a
intervalli fissi. Il cursore della velocità sul browser applica un throttling che invia i comandi al
massimo ogni 200 millisecondi, trattenendo sempre l'ultimo valore toccato: in questo modo puoi
trascinare il dito avanti e indietro sullo schermo del telefono senza intasare di pacchetti UDP la
Z21.

Rispetto al terminale, la pagina web porta con sé i pannelli multipli per controllare più locomotive
fianco a fianco senza uscire e rientrare dai menu. Ma avere più pannelli aperti sul computer era
qualcosa che JMRI permetteva già. Il vero salto di qualità è stato poter comandare l'impianto
contemporaneamente da web e da mobile, su più dispositivi accesi nello stesso momento: puoi avere la
dashboard aperta sul computer al piano di sotto e intanto regolare la velocità o accendere le luci
dal telefono o dal tablet al piano di sopra, collegati attraverso la rete privata Tailscale, vedendo
ogni cursore e ogni pulsante allinearsi all'istante su tutti gli schermi. Il backend controlla
continuamente anche se la centralina risponde, concedendole due tentativi a vuoto prima di
dichiararla disconnessa nell'interfaccia, così una singola perdita di pacchetto UDP non fa
lampeggiare falsi allarmi.

Per qualche settimana JMRI è rimasto dietro le quinte come fonte di lettura del file del roster.
Poi ho portato dentro il database del progetto sia la mappatura delle funzioni sia le tabelle di
velocità delle locomotive, aggiungendo un comando per ricaricare il parco mezzi a caldo senza
riavviare il server. Da quel giorno l'inversione dei ruoli è diventata definitiva: JMRI non si
accende più durante l'esercizio quotidiano. Serve soltanto quando aggiungo una locomotiva nuova, per
leggere il suo decoder, configurarne l'indirizzo e creare la sua scheda XML; una volta importato
quel file nel database di Z21-Terminal, tutto il resto passa dalla dashboard.

## 6. Vedere senza toccare: perché il motion detection fallisce

Finché sui due tracciati girava una sola locomotiva per binario, la sala controllo nel browser era
più che sufficiente. Una macchina sull'anello esterno, una sull'otto interno: potevano girare per
ore senza mai incontrarsi.

La complessità vera è esplosa quando ho messo **due treni sullo stesso tracciato**. Due locomotive
diverse, ciascuna con i propri vagoni agganciati dietro, lanciate a inseguirsi lungo lo stesso
circuito chiuso. Anche se imposti su entrambe lo stesso identico valore percentuale di velocità sul
cursore, due motori elettrici reali con due riduttori meccanici e due treni di peso diverso non
viaggiano mai esattamente alla stessa andatura. Giro dopo giro, il treno più veloce mangia
centimetri a quello davanti.

Se sei al piano di sopra, vedi la distanza accorciarsi e togli un filo di gas. Se stai programmando
al piano di sotto e guardi un flusso video che ha anche solo un paio di secondi di ritardo, quando
ti accorgi che sono vicini si sono già tamponati. Il software doveva smettere di essere un semplice
telecomando e diventare un regolatore automatico di distanza.

La prima strada che ho imboccato è stata quella più intuitiva e, col senno di poi, la più ingenua:
il motion detection classico con OpenCV. L'idea sembrava lineare: la telecamera inquadra un plastico
immobile, quindi tutto ciò che cambia da un fotogramma all'altro è un treno. Ho scritto e
affinato quattro varianti diverse dell'algoritmo di sottrazione dello sfondo, regolando soglie,
filtri morfologici e contorni. Nessuna ha funzionato.

La ragione è geometrica. La telecamera non guarda il plastico a piombo dal soffitto come una mappa
satellitare; lo guarda in diagonale, da un angolo dell'armadio. In prospettiva, un treno non è un
punto: è una sagoma allungata di mezzo metro, fatta dalla locomotiva e dalla fila di vagoni.
L'algoritmo che cerca i pixel in movimento fonde locomotiva e vagoni in un unico blocco che si
allunga e si deforma, il cui baricentro scivola continuamente verso i vagoni di coda, specialmente
in curva. Ma su un tracciato chiuso a me non interessa sapere che "un pezzo di treno sta passando di
lì": mi serve sapere l'istante esatto in cui passa la **testa** del treno, e soprattutto **quale**
delle due locomotive sia.

Rilevare il movimento era la domanda sbagliata. Serviva riconoscere l'identità.

## 7. Addestrare una rete neurale a riconoscere quattro locomotive

Un modello di visione artificiale che riconosca le tue locomotive, sotto la luce del tuo armadio e
dall'angolo della tua telecamera, non si scarica già pronto: va addestrato costruendo un dataset da
zero.

Il processo è artigianale. Ho mandato i treni a girare sul plastico registrando il flusso video
della telecamera RTSP, e dai filmati ho estratto un fotogramma ogni dieci, per evitare di riempire
l'archivio di immagini consecutive quasi identiche che non insegnano nulla di nuovo alla rete. Poi è
cominciato il lavoro di etichettatura manuale: aprire centinaia di fotogrammi, disegnare un riquadro
attorno a ogni locomotiva visibile e assegnarle un nome. Ho iniziato in locale con LabelImg e sono
poi passato a Roboflow, che permette di gestire le versioni del dataset nel browser, accelera
l'annotazione con un pre-etichettatore assistito ed esporta i pacchetti pronti per l'addestramento.

Le classi addestrate oggi sono quattro, corrispondenti alle quattro locomotive protagoniste delle
sessioni: la `1`, la `5`, la `7` e la `8`. La scelta di battezzare la classe del modello neurale
con il numero dell'indirizzo DCC in testa al nome non è stata una scorciatoia cosmetica, ma una scelta architetturale
precisa: quando la rete neurale vede una sagoma nel fotogramma e restituisce una classe che comincia con
`7`, il backend ha già in mano l'indirizzo di rete a cui spedire il pacchetto UDP di correzione sulla Z21, senza
tabelle di traduzione intermedie. Il rovescio della medaglia è un vincolo rigido: se un domani
cambiassi l'indirizzo interno del decoder della locomotiva 7, per gli occhi del modello
continuerebbe a chiamarsi 7 e i comandi finirebbero nel vuoto finché non si riaddestra o si rimappa
il modello.

Per la rete ho scelto la famiglia YOLO, lo standard di fatto per la visione in tempo reale, nella
versione nano (`yolov8n`). La svolta tecnica più importante, però, è stata il passaggio dai
classici riquadri dritti (paralleli ai bordi dello schermo) ai **riquadri orientati**, quelli che in
gergo si chiamano OBB (Oriented Bounding Boxes).

Una locomotiva vista in diagonale mentre affronta una curva è un oggetto lungo e inclinato. Se la
racchiudi in un rettangolo dritto, metà del rettangolo è occupata dal paesaggio intorno ai binari;
peggio ancora, quando due treni scorrono vicini su due binari affiancati, i due rettangoli dritti si
sovrappongono per gran parte dell'area e il filtro di soppressione del modello finisce per
cancellarne uno, facendolo sparire dal tracciamento. Un riquadro orientato ruota insieme alla cassa
della locomotiva, segue il profilo della locomotiva e non invade il binario vicino.

Anche lì il cammino non è stato lineare: il primo addestramento con i riquadri ruotati sembrava
peggiore sulla carta, perché il punteggio di confidenza sulle locomotive nel punto più lontano
dell'armadio scendeva rispetto al modello a riquadri dritti che sulla validazione toccava il
93 per cento di precisione media. L'avevo quasi scartato. Poi, regolando la risoluzione
d'ingresso e le soglie, l'ho rimesso sui binari veri: in esercizio reale, dove contano gli incroci e
la stabilità del centro geometrico della locomotiva, il modello orientato ha battuto tutti gli altri.

L'addestramento avviene in pochi minuti per una cinquantina di epoche su una GPU gratuita di Google
Colab; l'inferenza in produzione gira invece interamente in locale, compilata per
l'hardware della macchina su cui gira il backend. Sul PC collegato al plastico il modello viene
convertito in un motore **TensorRT** per la scheda Nvidia RTX 2060 Super; sul Mac di sviluppo viene
esportato in un pacchetto **CoreML** che sfrutta l'Apple Neural Engine. I tempi di pura inferenza,
misurati il 10 settembre 2026 su cinquanta iterazioni dopo il warm-up, sono di circa 3,9 millisecondi
a fotogramma sul PC (circa 250 fotogrammi al secondo teorici) e 5,2 millisecondi sul Mac. Il
riconoscimento neurale, insomma, non è mai il collo di bottiglia: il tempo vero lo consumano la
decodifica del flusso video RTSP e il disegno dei fotogrammi.

## 8. La geometria del tempo: i gate virtuali e i due tracciati

Questo è il cuore logico di Z21-Terminal.

Una volta che la telecamera sa dire in ogni fotogramma dove si trovano le locomotive, bisogna
trasformare quelle coordinate in pixel in una misura fisica affidabile che dica se due treni sullo
stesso binario stanno mantenendo la distanza oppure se uno sta rimontando sull'altro. Misurare la
distanza in pixel direttamente sull'immagine sarebbe un errore: a causa della prospettiva diagonale,
100 pixel in primo piano equivalgono a pochi centimetri di rotaia, mentre 100 pixel in fondo
all'armadio valgono mezzo metro.

La soluzione è stata spostare la misura dallo spazio al **tempo**, inventando i **gate**: rettangoli
orientati che disegno direttamente sul video dall'interfaccia web, posizionandoli sopra un punto
preciso del binario come se fossero fotocellule virtuali. Non c'è nessun sensore fisico sul legno;
ma nell'istante in cui il centro del riquadro di una locomotiva attraversa il gate sullo schermo, il
sistema registra il timestamp.

Da quel momento entra in gioco il concetto di **consist**: due treni completi, ciascuno formato
dalla sua locomotiva e dai suoi vagoni, che il software accoppia perché viaggiano sullo stesso
tracciato alla stessa velocità nominale e devono restare perfettamente distanziati.

Lo **scarto** (il $\Delta t$) è la differenza di tempo fra il passaggio di una locomotiva e quello
dell'altra sui traguardi virtuali. Se i due treni girano in perfetto sincronismo, passano sui
rispettivi traguardi nello stesso istante e lo scarto è zero. Se uno dei due ritarda o anticipa, lo
scarto cresce.

Ed è qui che la differenza geometrica fra i due tracciati del plastico ha imposto due modi diversi
di misurare:

* **Sul tracciato esterno, che è un anello regolare**, i due gate sono piazzati esattamente uno di
  fronte all'altro sui due lati dell'ovale, e i due treni partono agli antipodi. Qui le due
  locomotive devono restare sincrone **su entrambi i gate**: quando la prima attraversa il gate
  uno, la seconda deve attraversare il gate due; mezzo giro dopo, a ruoli invertiti, quando la
  prima passa sul gate due la seconda deve passare sul gate uno. Ogni singolo giro produce così due
  letture simmetriche dello stesso fenomeno, dimezzando il tempo di reazione del sistema.
* **Sul tracciato interno, che è disegnato a otto e non è un anello**, l'incrocio centrale e la
  geometria delle curve impediscono di piazzare due traguardi in punti perfettamente opposti e
  simmetrici. Lì l'approccio cambia: ciascuna delle due locomotive ha **il suo gate dedicato**, e
  l'unica cosa che conta è che quando la locomotiva di riferimento passa dal proprio gate, anche
  l'altra passi dal suo. Se tra i due passaggi si apre un ritardo, significa che hanno impiegato un
  tempo diverso a compiere l'intero giro dell'otto. Il motore di calcolo supporta entrambe le
  geometrie.

Quando lo scarto misurato supera la soglia critica, entra in azione l'anello chiuso di
compensazione. Il sistema non guida al posto mio e non insegue continuamente il valore con
micro-variazioni che farebbero oscillare di continuo i motori: interviene a gradini netti e
reversibili. Se l'automatismo è attivo e i treni sono in marcia, la locomotiva da correggere riceve
due passi di velocità in più o in meno (sempre due), e quando lo scarto rientra la correzione viene
annullata in un colpo solo, tornando alla velocità nominale senza decadimento graduale.

Se invece succede un imprevisto meccanico, come un vagone che svia su uno scambio, nessun algoritmo
di visione può rimetterlo sulle rotaie: per quello c'è il pulsante rosso che taglia l'alimentazione
DCC alla Z21 e ferma l'intero impianto in una frazione di secondo.

## 9. Scrivere nella memoria del treno in corsa

La compensazione di due passi durante la marcia è un ammortizzatore in tempo reale: tiene i due
treni a distanza di sicurezza durante la sessione, ma non cura il motivo per cui quelle due
locomotive, a parità di comando, vanno a velocità diverse. Per curare la causa bisogna scendere
nella memoria non volatile del decoder e riscrivere la sua **tabella di velocità**.

Dentro ogni decoder DCC i registri dalla CV 67 alla CV 94 formano una curva di 28 punti che
traduce il comando astratto inviato dalla centralina (da 1 a 126 passi) nella tensione effettiva
data al motore in quel punto della corsa. Due locomotive di marche diverse, o anche due modelli
simili con meccaniche usurate in modo differente, hanno curve di risposta diverse: una magari spunta
subito ai bassi regimi e poi si siede, l'altra ha bisogno di più tensione per vincere l'attrito
iniziale e poi allunga in alto.

La dashboard di Z21-Terminal mostra quella curva di 28 registri come un grafico interattivo.
Legge i valori attuali dal database (popolato all'origine dal file roster di JMRI): quella copia
non è una comodità, perché rileggerli dal binario è lento e incerto, con una lettura su due che va a
vuoto e qualche secondo perso a ogni tentativo, quindi il riferimento è il database e non il
decoder. Permette di ritoccarli a schermo e, con un clic, il backend li scrive direttamente sul
binario in modalità operativa POM mentre la locomotiva è sui binari: 28 pacchetti spediti in
sequenza con le pause richieste dal protocollo, meno di 3 secondi in tutto, risincronizzando subito
i nuovi valori nel database e conservando la curva precedente per poter annullare la modifica con un
solo comando di ripristino. La scrittura parte e basta: per un comando POM la Z21 non manda alcuna
conferma, e il successo si verifica rileggendo la CV su una ESU o dall'app Bluetooth su una Hornby.
È la funzione che ha reso superfluo qualsiasi programmatore esterno: la risposta del motore si tara
dalla stessa finestra con cui si guida.

Sopra questo meccanismo di scrittura ho costruito la parte che più si avvicina alla manutenzione
predittiva industriale.

Il sistema non si limita a mostrare i grafici: analizza lo storico delle ultime cinque sessioni
validate, dando un peso maggiore alla sessione in corso quando ha abbastanza dati, e allo storico
quando ne ha pochi, e scartando automaticamente tutti i passaggi registrati prima dell'ultima modifica apportata
a quel registro, per non farsi inquinare da dati vecchi. Se a un determinato regime di velocità una
locomotiva accumula un numero sufficiente di passaggi fuori tolleranza nella stessa direzione,
l'interfaccia accende un suggerimento: propone di alzare o abbassare di un singolo punto il registro
CV corrispondente a quella fascia di velocità.

Anche qui l'hardware reale impone le sue leggi. Alcuni decoder, come gli ESU LokSound e LokPilot,
tengono bloccati gli estremi della tabella (la CV 67 fissa a 1 e la CV 94 fissa a 255) e scalano i
valori intermedi tra la velocità minima (CV 2) e la massima (CV 5). Il decoder Hornby della
locomotiva 7 fa il contrario: è un NMRA puro, con tutte e 28 le celle modificabili e le CV 2 e 5
ignorate. Il backend conosce il tipo di decoder di ogni locomotiva: se il calcolo statistico
chiedesse di ritoccare una cella protetta all'estremo, sposta automaticamente la proposta sulla CV2
per il passo più basso e sulla CV5 per quello più alto.

Io guardo la proposta, vedo i dati e il numero di passaggi che l'hanno generata e decido se premere il
tasto di scrittura. Non è un pilota automatico cieco che sovrascrive il firmware da solo: è un
analista che ha contato gli scarti al posto mio e mi sottopone la modifica pronta da firmare.

## 10. La telemetria di una micro-flotta

Perché un motore di suggerimento possa funzionare, sotto deve esserci una raccolta dati rigorosa.
Ogni volta che sul plastico accade un fatto fisicamente rilevante, il backend lo struttura e lo
mette in coda per la scrittura su database.

Il sistema non registra un flusso indistinto di log testuali, ma quattro famiglie precise di eventi
tipizzati:
1. **Lo scarto temporale ($\Delta t$)**: quale consist, quale coppia di gate, il valore
   in secondi al millesimo e la classificazione di gravità (normale, attenzione, critico).
2. **La telemetria della visione artificiale**, campionata ogni 5 secondi: fotogrammi elaborati
   al secondo, confidenza media del riconoscimento per ciascuna locomotiva e percentuale di
   rilevamenti persi.
3. **I comandi di velocità**: indirizzo della macchina, passo precedente, passo nuovo e soprattutto
   l'origine del comando, distinguendo la mano dell'operatore dall'intervento automatico della
   compensazione.
4. **Il tempo effettivo di moto** di ogni singola locomotiva, accumulato solo mentre il motore gira
   davvero, che alimenta i contatori per gli intervalli di pulizia e lubrificazione.

Gli eventi sono raggruppati in **sessioni**. Una sessione nasce quando il sistema inizia a lavorare,
ma resta in uno stato provvisorio finché non viene calcolato il primo scarto $\Delta t$ reale tra
due treni: solo allora viene marcata come *validata*. Se accendo la dashboard solo per spostare una
locomotiva a mano o fare un test a vuoto, alla partenza successiva quella sessione priva di misure
viene ripulita automaticamente, così lo storico analitico contiene soltanto corse vere.

Nella scheda Analytics del browser queste serie temporali diventano grafici interattivi e
report di sessione. Quando una sessione dura a lungo e accumula migliaia di punti, il backend non
spedisce tutti i dati grezzi al browser rischiando di inchiodare il rendering: applica un algoritmo
di sottocampionamento (LTTB, Largest-Triangle-Three-Buckets) che riduce il numero di punti
conservando intatti i picchi e la forma visiva della curva.

Il valore di questa telemetria non è estetico; è la differenza fra andare a sensazione e misurare.
Di recente, dopo aver applicato i ritocchi alla tabella di velocità di una locomotiva che faticava a
tenere il passo della compagna sull'anello esterno, ho confrontato le sessioni prima e dopo la
cura: la quota di passaggi fuori tolleranza era scesa da circa uno su due a uno su sette, con gli
scarti raccolti in due bande strettissime e stabili. A occhio nudo avrei detto "sembra andare
meglio"; con il database ho potuto misurare di quanto.

## 11. Smettere di copiare file: un solo database e una sola configurazione

Per diversi mesi l'architettura del progetto ha sofferto di un problema comune a molti
sistemi nati in fretta: aveva due copie separate di dati e configurazione.

Sul Mac, al piano di sotto, scrivevo il codice e facevo le analisi; sul PC Windows con la scheda
Nvidia, al piano di sopra, girava il backend in produzione collegato alla Z21. Ognuna delle due
macchine aveva il proprio file SQLite locale per gli eventi e il proprio file `config.json` per le
coordinate dei gate, i consist e le soglie. Il risultato era un disallineamento
continuo: disegnavo un gate sul PC, poi aggiornavo il codice e perdevo la
modifica; oppure volevo studiare dal Mac la sessione appena corsa sul plastico e dovevo copiare a
mano il file del database attraverso la rete, col rischio costante di sovrascrivere la copia buona.

Ho risolto il problema in due passaggi strutturali che hanno portato il progetto allo standard di un
sistema distribuito vero.

Il primo passo è stato eliminare i file SQLite locali e centralizzare i dati in un unico database
**PostgreSQL**, ospitato su un Raspberry Pi 4 sempre acceso nella rete di casa e raggiungibile da
ogni macchina attraverso la VPN Tailscale. Non c'è più nulla da copiare o sincronizzare: la sessione
che corre sul PC è immediatamente visibile dal Mac mentre sta ancora avvenendo.

Avere un database unico condiviso da più macchine apre però il problema opposto: cosa succede se per
errore lascio acceso il backend sul PC e ne avvio un secondo sul Mac? Il secondo processo vedrebbe
una sessione aperta, penserebbe a un crash precedente e la chiuderebbe, inquinando i dati. Per
impedirlo alla radice, all'avvio il backend chiede a PostgreSQL un lock esclusivo di sessione
(`pg_try_advisory_lock`). Il primo che parte ottiene il lock e diventa l'unico scrittore
autorizzato; se un secondo backend si accende su un'altra macchina, trova il lock occupato, lo
dichiara nei log e passa automaticamente in modalità di sola lettura sulle sessioni: non ne crea,
non ne chiude e non ne cancella. Non è una procedura affidata alla memoria dell'operatore: è un
vincolo atomico garantito dal motore del database.

Il secondo passo ha risolto il problema della configurazione. Il vecchio file `config.json`, che
veniva continuamente riscritto dall'interfaccia web e puntualmente sovrascritto ogni volta che
allineavo il codice tra le due macchine, è sparito. Oggi l'intera configurazione dell'impianto
(coordinate dei gate, consist, locomotive, funzioni, soglie) vive dentro PostgreSQL come un singolo
documento JSONB nella tabella `config`.

Dentro la cartella del progetto è rimasto soltanto `config.seed.json`, la configurazione iniziale di
riferimento: il backend la legge solo se trova la tabella del database completamente vuota, oppure
come copia di riserva in memoria se il Raspberry Pi dovesse essere irraggiungibile, permettendo ai
treni di continuare a girare anche a database spento (e bloccando con un messaggio esplicito solo il
salvataggio di nuove impostazioni). Le credenziali della telecamera e i flag di debug restano
invece isolati in un piccolo file separato su ciascuna macchina, `config.local.json`, che all'avvio
si sovrappone al documento letto dal database.

Oggi, se sposto di due pixel un gate dalla dashboard del PC, il Mac vede la nuova geometria
all'istante; e quando aggiorno il software in produzione con un comando da remoto, nessuna
configurazione calibrata sul campo può più andare perduta.

## 12. I confini fisici del sistema

Anche un impianto che funziona ha i suoi confini fisici, e dichiararli fa parte del progetto.

Il primo confine è **l'ottica**: la visione artificiale dipende dalla luce dell'armadio e dalla
prospettiva. Nel tratto più lontano dall'obiettivo, o quando un riflesso colpisce la cassa, una
locomotiva può sparire dal riconoscimento per qualche fotogramma; il sistema resta stabile
non perché la rete neurale sia infallibile su ogni singolo frame, ma perché le misure ai gate sono
frequenti e le correzioni di velocità sono piccole e reversibili.

Il secondo confine è che **il modello conosce solo le classi addestrate**: la rete riconosce solo
le quattro locomotive su cui è stata addestrata (`1`, `5`, `7` e `8`). Se poso sui binari una quinta
locomotiva non addestrata (come la `6`, che oggi uso spesso in manuale), posso guidarla
tranquillamente dal browser perché i pacchetti DCC viaggiano sul suo indirizzo e non hanno bisogno
degli occhi della telecamera, ma per il sistema di tracciamento quella macchina è invisibile: non fa
scattare i gate, non genera scarti $\Delta t$ e non gode della compensazione automatica.

Il terzo confine è che questo **non è un sistema di sicurezza ferroviaria certificato**: è un
sistema di assistenza alla regolazione della marcia, progettato per lavorare con un operatore che
controlla e con un pulsante hardware pronto a togliere tensione ai binari.

## 13. Dal plastico alla fabbrica: ricerca ibrida, agenti e blocchi di sicurezza

Fin qui Z21-Terminal è un sistema che misura, regola e registra. Ma una volta che hai un database
PostgreSQL pieno di telemetria reale, curve di taratura e sessioni storiche, ti accorgi di un
limite che chiunque lavori con gli impianti industriali conosce a memoria: **i dati ci sono tutti, ma
rispondono solo alle domande per cui hai già programmato un grafico**.

Se vuoi vedere la curva dello scarto di ieri, apri la scheda Analytics e la trovi. Ma se la domanda
è *"perché la locomotiva 7 continua ad andare a velocità irregolare, se in media ormai tiene il passo
della 8?"*, nessun grafico da solo ti dà la risposta. La risposta vera è divisa in due mondi che di
solito non si parlano. Da una parte ci sono le serie temporali nel database: prima di un paio di
correzioni alle CV la 7 era stabilmente più lenta della 8 al 60, 70 e 80 per cento del gas, dopo la
segue quasi esattamente. Dall'altra c'è la conoscenza scritta, sparsa fra manuali dei decoder e note
sui guasti, dove è annotata la causa che le correzioni non possono togliere: un condensatore SMD di
circa mezzo millimetro, che serviva a livellare la corrente del motore, si è staccato dalla scheda.
Da allora luci e suono, accesi o spenti, cambiano la corrente assorbita e la velocità oscilla un po'
sopra e un po' sotto.

Nel modellismo è una curiosità tecnica; in uno stabilimento produttivo è la differenza fra
risolvere un fermo linea in dieci minuti o tenerlo bloccato mezza giornata aspettando l'unico
tecnico senior che si ricorda di quel guasto.

Da questa osservazione nasce il livello successivo, che vive nel progetto gemello
`z21-OpenSearch`: sopra i dati vivi di Z21-Terminal, un blocco di **ricerca ibrida, agenti AI e
controllo decisionale per flotte IoT**.

L'architettura rispetta una separazione ferrea delle responsabilità. È costruito il primo pezzo, la
ricerca sui documenti; il resto è progettato ed è il passo successivo.

1. **Z21-Terminal resta l'unica fonte di verità e l'unico componente che comanda l'hardware**:
   continua a scrivere gli eventi nel PostgreSQL condiviso sul Raspberry Pi e a governare i treni.
   Non subisce alcuna modifica al proprio schema dati.
2. **Un unico motore di ricerca (OpenSearch) per documenti e, poi, numeri**: oggi contiene la
   documentazione del progetto, i manuali dei decoder, le definizioni delle CV prese da JMRI, i
   valori letti dalle locomotive e le note sui guasti, caricati con un comando. Il passo successivo è
   un servizio che segue il database sul Raspberry Pi in sola lettura e copia nell'indice le corse dei
   treni, recuperando alla ripartenza gli eventi arretrati.
3. **Cercare contemporaneamente per codice esatto e per significato (ricerca ibrida)**: un database
   relazionale è ottimo per fare conti sui numeri, ma fatica a cercare concetti dentro un manuale.
   OpenSearch unisce nello stesso motore la ricerca per parola chiave (indispensabile per trovare una
   sigla precisa come `CV67` o `POM`) e la ricerca per significato: chiedendo quale CV regola la
   velocità massima si arriva al CV5 senza conoscerne il numero.
4. **Un assistente AI che risponde con le fonti**: invece di generare risposte a caso o scrivere
   query libere, usa funzioni dedicate, collegate tramite lo standard MCP. Oggi ne ha due:
   `hybrid_search`, che cerca nei documenti, e `device_history`, che legge dal database i valori delle
   CV registrati dalla dashboard. Il disegno ne prevede altre due, aggregare le corse e proporre una
   correzione delle CV, più la storia delle corse di una locomotiva. A guidarlo nella chat è
   l'agente di OpenSearch (ML Commons, dentro la distribuzione): tiene la conversazione e decide
   quando cercare. La chat si apre da un pulsante della dashboard e risponde nella lingua di chi
   chiede.
5. **Un filtro di sicurezza prima di qualsiasi modifica alle CV** (progettato): prima che una
   proposta venga mostrata all'operatore, un modello decisionale riceve curva attuale, limiti del
   decoder e note sui guasti, classifica la causa e valuta se la modifica è sicura. Per la locomotiva
   7 dovrebbe fermare un'altra correzione che insegua l'andamento irregolare, perché un pezzo staccato
   non si ripara con una CV. In ogni caso la proposta è solo una simulazione: sulla locomotiva non si
   scrive niente. Il modello è Jev, l'unico pezzo non aperto, e va dichiarato; resta solo se in prova
   blocca ciò che un normale modello, obbligato a rispondere in formato fisso, lascerebbe passare.

Così il percorso iniziato con quel primo script da terminale arriva a compimento. Un trenino chiuso
in un armadio di legno al piano di sopra diventa una linea IoT completa, dal singolo
pacchetto UDP mandato sui binari fino alla diagnosi assistita sui manuali di manutenzione:
abbastanza piccola da stare in una stanza di casa, e abbastanza vera da mostrare come si governa una
flotta industriale.

---

## 14. Come funziona: il giro di una domanda

*Nota di scaletta: nel talk dedicato a OpenSearch questa parte potrà essere anticipata verso l'inizio,
perché è ciò che interessa a quel pubblico.*

### 14.1 Dalla domanda alla risposta

```mermaid
sequenceDiagram
    participant T as Tu
    participant A as Agente OpenSearch
    participant D as DeepSeek
    participant M as z21-ops (MCP)
    participant Q as Qwen Embedding
    participant O as OpenSearch
    T->>A: domanda, in italiano o in inglese
    A->>D: istruzioni e domanda
    D-->>A: cerca con questa domanda in inglese
    A->>M: hybrid_search
    M->>Q: testo della domanda
    Q-->>M: vettore
    M->>O: testo e vettore
    O-->>M: brani trovati
    M-->>A: brani con le fonti
    A->>D: brani trovati
    D-->>A: risposta
    A-->>T: risposta e fonti, nella lingua della domanda
```

L'agente di OpenSearch fa il giro, DeepSeek traduce e scrive, Qwen trasforma il testo in numeri,
OpenSearch cerca. I risultati tornano a DeepSeek senza ripassare da Qwen.

### 14.2 L'agente di OpenSearch e le due porte dell'MCP

L'agente non lo abbiamo programmato: è una funzione di ML Commons, il plugin incluso in OpenSearch. Lo
abbiamo registrato dandogli quattro cose: il modello di chat (un connettore verso DeepSeek), le
istruzioni, la memoria delle conversazioni, salvata in indici di OpenSearch, e due strumenti: la
ricerca nei documenti e la lettura dei valori registrati nel database.

La ricerca non è stata convertita: ha una porta in più. In modalità `stdio` il programma lancia lo
strumento sul proprio computer, ed è così che la usa OpenCode dal terminale. L'agente sta in un
contenitore e non può lanciare niente sul Mac, quindi il servizio di chat espone la stessa ricerca in
`Streamable HTTP`, in ascolto solo sul Mac.

```mermaid
flowchart LR
    D[Dashboard] --> S[Servizio di chat]
    subgraph O[OpenSearch]
        A[Agente]
        I[(Indice)]
    end
    S --> A
    A <--> L[DeepSeek]
    A -->|MCP via HTTP| R["Ricerca, sul Mac"]
    R <-->|testo e vettore| Q[Qwen Embedding]
    R -->|cerca| I
    A -->|MCP via HTTP| V["Valori registrati, sul Mac"]
    V -->|sola lettura| P[(Postgres sul Raspberry Pi)]
```

OpenSearch esce per chiamare noi, e noi rientriamo in OpenSearch a cercare. Il motivo è che la nostra
ricerca ha regole che una ricerca generica non ha: la famiglia del decoder, le note della locomotiva,
un valore vecchio mai spacciato per attuale.

Il secondo strumento passa dalla stessa porta e legge il database in sola lettura: l'assistente dice
l'ultimo valore registrato e avverte che fuori dalla dashboard può essere cambiato.

### 14.3 Come si riempie l'indice

```mermaid
flowchart LR
    F["Wiki, manuali,<br/>definizioni, roster"] --> C[Caricatore]
    C -->|testo| Q[Qwen Embedding]
    Q -->|vettori| C
    C -->|testi e vettori| O[(OpenSearch)]
```

### 14.4 Chi fa cosa

| Chi | Cosa fa |
|---|---|
| L'agente di OpenSearch (open source) | Riceve la domanda, passa al modello le istruzioni e la conversazione, esegue lo strumento che il modello chiede. Ne ha uno solo |
| DeepSeek, il modello di chat (open-weight) | Non cerca. Traduce la domanda in inglese, chiede lo strumento di ricerca, legge i brani trovati e scrive la risposta |
| Il server MCP `z21-ops`, con gli strumenti `hybrid_search` e `device_history` | È il punto di contatto: chiede il vettore al modello di embedding, interroga OpenSearch e legge i valori registrati nel database |
| Qwen3 Embedding 8B, il modello di embedding (open-weight) | Trasforma il testo in vettori, cioè in numeri che ne rappresentano il significato. Non traduce |
| OpenSearch (open source) | Conserva testi e vettori ed esegue la ricerca, per parole e per significato, poi unisce le due classifiche |

Qwen lavora anche prima, quando si carica l'indice: ogni brano di documento diventa un vettore, e lì è
il caricatore a chiamarlo, fuori dall'MCP. Cambiare modello di embedding significa ricaricare l'indice;
il modello di chat si cambia quando si vuole.

Per le domande del pubblico: il modello di embedding non fa parte di OpenSearch, è un modello
open-weight che abbiamo scelto noi, chiamato via rete e sostituibile. OpenSearch conserva i vettori e
fa la ricerca.

### 14.5 Dove gira: perché Colima

Il filo conduttore è l'open source. I container sono processi Linux, quindi su un
Mac serve una macchina virtuale Linux che faccia girare il motore Docker. La creiamo con Colima
(licenza MIT, solo riga di comando) al posto di Docker Desktop, che è proprietario e per le aziende
grandi è a pagamento. Il motore e il comando `docker` restano, e sono open source anche loro. Colima
si accende e si spegne da script, senza niente che parta al login. In produzione su Linux non serve,
e i file Compose restano gli stessi.

### 14.6 La demo: domande di esempio

I numeri dei CV non si ricordano: si descrive quello che si vuole fare e
l'assistente trova il CV. Va nominata la locomotiva, perché lo stesso numero cambia da un produttore
all'altro.

| | Domanda | Cosa deve dire |
|---|---|---|
| 1 | Quale CV devo modificare per cambiare la velocità minima della locomotiva 1? | CV2 (Vstart), default 3 |
| 2 | Quale CV definisce la velocità massima della locomotiva 5? | CV5 (Vhigh) |
| 3 | Quale CV devo modificare per rendere più graduale la partenza della locomotiva 6? | CV3, default 11; CV4 fa lo stesso in frenata |
| 4 | Che valore ha il CV29 nella locomotiva 8 e cosa significa? | 30: 28/128 passi, analogico e RailCom attivi, tabella di velocità in uso, indirizzo corto |
| 5 | Come scelgo quali fischi e trombe suonano con F2 sul decoder Hornby? | CV205 sceglie i suoni inclusi, CV206 la sequenza o l'ordine casuale |
| 6 | Quanto vale adesso il CV5 della locomotiva 1? | 137, registrato dalla dashboard; fuori dalla dashboard può essere cambiato |

La sesta chiude apposta il giro: il valore non sta in nessun documento, l'assistente lo legge dal
database e avverte che può essere stato cambiato, invece di spacciarlo per certo. L'elenco completo, con le cose da non chiedere, è in
`../../z21-OpenSearch/docs/demo-questions.md`.

---

## Glossario

**DCC (Digital Command Control)**: lo standard digitale con cui la centralina comunica con i treni
attraverso le rotaie, trasmettendo sullo stesso metallo sia l'alimentazione elettrica sia i
pacchetti di comando indirizzati alle singole locomotive.

**Decoder**: la scheda a microcontrollore installata dentro la locomotiva che legge i pacchetti DCC
dalle ruote e pilota motore, luci e suoni.

**CV (Configuration Variable)**: i registri di memoria non volatile numerati dentro il decoder che
conservano l'indirizzo, le inerzie e i 28 punti della tabella di velocità (CV 67-94).

**POM (Programming on the Main)**: la modalità operativa del protocollo DCC che permette di
riscrivere i registri CV di una locomotiva in corsa direttamente sul tracciato principale, senza
spostarla su un binario di programmazione dedicato.

**Consist**: l'accoppiamento logico di due treni distinti (ciascuno con la propria locomotiva e i
propri vagoni) che viaggiano sullo stesso tracciato e devono mantenere costante la propria distanza.

**Gate**: un traguardo virtuale disegnato come rettangolo orientato sopra il flusso video. Non è un
sensore fisico sul binario: registra l'istante esatto in cui il centro geometrico della locomotiva
lo attraversa.

**Scarto ($\Delta t$)**: la differenza di tempo in secondi fra il passaggio di una locomotiva sul
proprio gate e il passaggio dell'altra locomotiva del consist sul gate corrispondente. Misura quanto
i due treni sono fuori fase lungo il tracciato.

**Z21**: la centralina digitale Roco (nel progetto il modello base bianco, hardware `0x0203`, oggi
chiamato Z21 Start) che fa da ponte fra la rete locale UDP e il segnale DCC sui binari.

**X-Bus**: il protocollo binario a pacchetti, incapsulato in UDP sulla porta 21105 della Z21, con
cui il backend invia comandi di trazione, funzioni e alimentazione.

**JMRI (Java Model Railroad Interface)**: il software open source storico del ferromodellismo
digitale; nel progetto è stato superato per l'esercizio quotidiano e viene usato solo quando
aggiungo una locomotiva nuova, per leggerne il decoder e creare la sua scheda XML da importare nel
database.

**RTSP (Real Time Streaming Protocol)**: il protocollo di rete usato per acquisire il flusso video
in diretta dalla telecamera puntata sul plastico.

**YOLO e OBB (Oriented Bounding Boxes)**: la rete neurale di visione artificiale in tempo reale e la
sua variante a riquadri ruotati, capace di seguire l'inclinazione della locomotiva in curva senza
sovrapporsi ai binari adiacenti.

**TensorRT e CoreML**: i due motori di compilazione nativa del modello neurale, rispettivamente per
la scheda grafica Nvidia del PC di produzione e per l'Apple Neural Engine del Mac di sviluppo.

**LTTB (Largest-Triangle-Three-Buckets)**: l'algoritmo di riduzione delle serie temporali usato
nella dashboard per comprimere migliaia di eventi conservando i picchi e la forma visiva del
grafico.

**MCP (Model Context Protocol)**: il protocollo standard con cui un agente usa funzioni esterne dotate
di un'interfaccia definita. Qui espone la ricerca su OpenSearch, e nel disegno altri tre strumenti,
impedendo all'agente di interrogare liberamente indice e database.