# Comportamento delle speed table nei decoder

Non tutti i decoder DCC implementano la speed table allo stesso modo, e la differenza decide come si usa lo
Speed Table Viewer e come si fa speed matching:

1. **NMRA standard**: i valori CV67-94 sono la velocità, punto.
2. **ESU mfx (LokSound, LokPilot)**: i CV67-94 sono una curva percentuale scalata tra CV2 (Vstart) e CV5 (Vhigh).

Il tipo di decoder di ogni locomotiva non è scritto qui: sta nella configurazione (campo `decoder` della
locomotiva, tab Locomotives delle impostazioni) e viene mappato in `backend/services/decoder_helpers.py`
(`DECODER_TYPE_MAP`, sottostringa del nome del decoder, default NMRA).

## ESU mfx

**Come funziona**:

- CV2 (Vstart) è la velocità minima, CV5 (Vhigh) quella massima.
- CV67 (step 1) è **fisso a 1**, CV94 (step 28) **fisso a 255**, non editabili.
- CV68-93 (step 2-27) definiscono la forma della curva.

```
velocità effettiva = Vstart + (CV[step] / 255) * (Vhigh - Vstart)
```

Esempio con CV2=3, CV5=91, CV80 (step 14)=128: step 1 vale circa 3.3, step 14 circa 47, step 28 vale 91. Lo
stesso CV80 in un decoder NMRA darebbe una velocità completamente diversa.

**Perché l'ordine conta**: CV2/CV5 definiscono l'intervallo, CV68-93 la forma dentro l'intervallo. Se si
cambiano gli estremi dopo aver tarato la curva, la curva va rifatta: ogni valore viene riscalato.

L'indicazione di JMRI DecoderPro è la stessa: "When speed matching to a loco the Minimum and Maximum speeds MUST
be matched first using CVs 2 and 5 ONLY, then use CVs 68 to 93 to match the remaining 26 speed steps."

## NMRA standard

CV67-94 sono velocità dirette, tutti e 28 editabili; con CV29 bit 4 attivo CV2 e CV5 sono ignorati. Non c'è
scaling e non c'è ordine obbligato: ogni step è indipendente. Una tabella lineare di partenza è CV67=9,
CV68=18, e così via fino a CV94=255.

## Metodo di speed matching

Vale per entrambi i tipi, cambia solo quale CV si tocca:

1. **Si parte dalla velocità massima (CV5)**, non dal minimo: è il punto in cui la differenza tra le due
   locomotive si vede meglio e in cui un errore di scala falsa tutto il resto. Su un decoder ESU si regola CV5,
   su uno NMRA il CV94. Se il decoder è ESU si sistema poi anche CV2, che è l'altro estremo.
2. **Poi si tara la curva**, step per step, sui punti che si usano davvero (tipicamente i decimi di
   percentuale, cioè i checkpoint del viewer).
3. **Si accetta quando lo stesso punto di riferimento sul plastico ripete lo stesso distacco**: si fa passare il
   convoglio due o tre volte dallo stesso punto e si guarda se il gap tra le due locomotive è sempre quello, non
   se è zero. Un distacco costante è una curva corretta; uno che cambia da un giro all'altro è ancora una curva
   da toccare. Il confronto è sempre tra le due locomotive dello stesso convoglio, allo stesso punto, alla
   stessa velocità.

Il Δt misurato dal tracking è la versione numerica di quella osservazione ([COMPUTER_VISION.md](COMPUTER_VISION.md)),
e le raccomandazioni ne sono la traduzione in CV ([SPEED_TABLE_RECOMMENDATIONS.md](SPEED_TABLE_RECOMMENDATIONS.md)).

## Convoglio misto (ESU + NMRA)

Un convoglio con una locomotiva ESU e una NMRA non si pareggia solo con i CV, perché i due decoder leggono lo
stesso valore in modo diverso. Due strade:

* **A: forzare lo stile NMRA sulla ESU** (estremi a valori estremi, poi pareggiare CV67-94). Sconsigliata: la ESU
  scala comunque, il comportamento resta non lineare.
* **B: pareggiare gli estremi della ESU sui valori NMRA dell'altra e lasciare il resto al Virtual Consist Mode**,
  che compensa in tempo reale. È la strada scelta: il tracking aggiusta ciò che i CV non possono.

La configurazione del convoglio (Virtual Mode, auto compensazione) sta nel database e si modifica dal Consist
Manager; i dettagli in [VIRTUAL_CONSIST_MODE.md](VIRTUAL_CONSIST_MODE.md).

## Zimo MX630

Il decoder Zimo è trattato come NMRA (`MX630` in `DECODER_TYPE_MAP`). Se un giorno si volesse sfruttare una delle
sue modalità di speed table estese, va prima verificato in DecoderPro quale curva usa davvero: il valore di CV29
bit 4 e il comportamento degli estremi. Fino ad allora la mappatura NMRA è quella sicura.

## Riferimenti

- JMRI DecoderPro, definizione del decoder ESU LokSound.
- Manuale LokProgrammer, sezione mfx speed table.
- NMRA S-9.2.2, Speed Table Configuration Variables.
