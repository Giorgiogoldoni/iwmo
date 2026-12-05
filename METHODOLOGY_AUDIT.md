# IWMO — metodologia di ricostruzione e audit

Aggiornato: 5 dicembre 2026

## Stato dei dati

- Fondo: iShares Edge MSCI World Momentum Factor UCITS ETF (IWMO), ISIN IE00BP3QZ825.
- Benchmark dichiarato da BlackRock: MSCI World Momentum Index (Net).
- BlackRock dichiara ribilanciamento trimestrale e metodologia di replica ottimizzata.
- Ultimo snapshot API ufficiale acquisito: 5 dicembre 2026, 384 righe complessive: 351 azioni e 33 righe non azionarie (cash, valute, margini e futures). Il conteggio delle azioni è quindi coerente con le 351 partecipazioni indicate dalla scheda iShares consultata il 3 dicembre.
- Gli snapshot locali con 381 righe e fonte Rebalix sono dati di terzi e non vanno trattati come holdings ufficiali BlackRock.
- Il monitor ora interrompe l'esecuzione se non riesce a scaricare una fonte ufficiale. Nessun fallback Rebalix può sovrascrivere l'ultimo snapshot ufficiale.

## Regole MSCI da implementare

La metodologia Momentum MSCI è stata modificata con efficacia dalla revisione di agosto 2025:
- revisione trimestrale anziché semestrale;
- implementazione parziale del turnover: le variazioni di peso e le nuove inclusioni sono applicate gradualmente, con metà della variazione verso il peso pro-forma al momento della revisione.
- un aggiornamento MSCI del 19 agosto 2026 chiarisce il trattamento dei titoli con Momentum Score mancante nei Momentum Tilt Indexes. La regola va verificata sul testo metodologico aggiornato prima di estenderla a IWMO.

Per le revisioni ordinarie, la costruzione del Momentum Score segue i passaggi seguenti (metodologia MSCI pubblicata nell'aprile 2025; gli aggiornamenti successivi sopra indicati vanno applicati):

1. Universo: tutti i componenti dell'indice Parent MSCI World alla data di riferimento.
2. Rendimenti locali a 6 e 12 mesi, entrambi con esclusione dell'ultimo mese:
   - 6 mesi: prezzo a T-1 rispetto al prezzo a T-7;
   - 12 mesi: prezzo a T-1 rispetto al prezzo a T-13.
3. Sottrazione del tasso privo di rischio a breve termine nella valuta locale.
4. Aggiustamento per rischio: rendimento diviso per volatilità annualizzata dei rendimenti settimanali locali degli ultimi 3 anni.
5. Standardizzazione separata in Z-score dei segnali a 6 e 12 mesi.
6. Combinazione 50% / 50%, nuova standardizzazione e winsorization dello Z-score finale a +/-3.
7. Trasformazione in Momentum Score:
   - se Z > 0: 1 + Z;
   - se Z < 0: 1 / (1 - Z).
8. Ranking decrescente dello Z-score non winsorizzato. Il numero di titoli selezionati è fisso per l'indice e dipende dalle regole MSCI di copertura; a parità di score prevale il titolo con peso maggiore nel Parent Index.
9. Peso teorico: Momentum Score moltiplicato per il peso di capitalizzazione nel Parent Index; successiva normalizzazione e applicazione del limite per emittente.
10. Applicazione dei buffer di mantenimento e della regola di turnover parziale vigente.

## Distinzione indispensabile: indice e ETF

IWMO non è tenuto a replicare ogni peso dell'indice in modo perfetto: BlackRock dichiara replica fisica ottimizzata. L'audit deve quindi separare:
- peso teorico dell'indice MSCI;
- peso osservato nell'ETF;
- scostamento di replica (tracking / optimization);
- cambiamenti dovuti a flussi, liquidità, corporate actions e gestione del fondo.

## Output dell'audit

Per ogni revisione trimestrale:
- data di osservazione, data di annuncio e data effettiva;
- universo Parent Index disponibile e copertura dei dati;
- rendimento 6m/12m, tasso risk-free locale, volatilità, Z-score e Momentum Score;
- rango, peso Parent, peso teorico MSCI;
- peso effettivo IWMO prima e dopo la revisione;
- variazione teorica, variazione effettiva e quota di turnover implementata;
- classificazione: nuova entrata, mantenimento, uscita, incremento, riduzione o scostamento da ottimizzazione.

## Cosa non è ancora dimostrabile

Il solo storico delle partecipazioni IWMO non consente di ricostruire la selezione MSCI: mancano i candidati esclusi dal Parent Index, i pesi Parent storici e una serie storica completa di prezzi locali, valute e tassi risk-free. Un ranking calcolato solo sui titoli già detenuti è un proxy descrittivo, non una replica della selezione MSCI.

Il calcolo in monitor_holdings.py è un proxy basato sui titoli disponibili e sui dati Yahoo; non è il Momentum Score ufficiale MSCI e non spiega le esclusioni dal Parent. Quando il 12 mesi è assente, il motore usa il solo 6 mesi, come previsto dalla metodologia MSCI; resta necessario avere una volatilità settimanale sufficientemente lunga per il risk adjustment.

## Criteri per dichiarare il motore validato

- Fonte holdings ufficiale BlackRock/iShares verificata nel log e nei metadati.
- Snapshot con data effettiva e numero di righe coerente con la scheda BlackRock della stessa data.
- Universo Parent MSCI storico ricostruito senza survivorship bias.
- Regole e versione metodologica applicate in base alla data di revisione.
- Confronto pesi teorici / pesi osservati con metriche di errore e copertura.
- Nessuna conclusione sulle entrate/uscite finché l'universo dei candidati esclusi non è disponibile.


## Integrazione AZIONARIO — radar candidati separato

Il repository [Giorgiogoldoni/azionario](https://giorgiogoldoni.github.io/azionario/) è usato come universo aggiuntivo di ricerca, non come sostituto dell'universo Parent MSCI World.

### Perimetro e primo risultato — 5 dicembre 2026

- Il processo legge soltanto le sezioni azionarie EU, IT e US; esclude ETF, leva, ETP e liste tematiche.
- Universo AZIONARIO: 1.242 azioni (468 EU, 279 IT, 495 US).
- Snapshot IWMO: 384 line item totali, di cui 351 classificati come azioni.
- Matching conservativo: 176 titoli AZIONARIO associati a partecipazioni IWMO; il matching usa ticker esatto, nome normalizzato e ticker-base solo con similarità del nome elevata.
- Storici calcolabili: 1.190 su 1.242; 47 storici non disponibili o insufficienti.
- Candidati non abbinati con storico calcolabile: 757 nel gruppo principale Europa+USA e 260 nella watchlist italiana estesa.

### Calcolo e ranking

- Rendimenti 6 e 12 mesi con esclusione approssimata dell'ultimo mese (offset di 22 sedute).
- Volatilità stimata su circa un anno, campionando le chiusure giornaliere ogni cinque sedute e annualizzando.
- Rendimenti corretti per la volatilità.
- Z-score separati per il gruppo Europa+USA e per il gruppo Italia; per ciascun gruppo i segnali a 6 e 12 mesi sono standardizzati separatamente, combinati 50/50, standardizzati nuovamente, limitati a +/-3 e trasformati in uno score leggibile.
- Sono conservati anche il segnale e lo score già pubblicati da AZIONARIO.

La pagina pubblica è `candidates.html`; il file dati completo è `holdings/azionario_candidates.json` e la graduatoria esportabile è `holdings/azionario_candidates.csv`. Il workflow `IWMO AZIONARIO Candidate Radar` aggiorna il radar nei giorni feriali e può essere lanciato manualmente.

### Limiti che restano

Questo radar è intenzionalmente chiamato **Momentum proxy AZIONARIO** e non è una replica MSCI. Gli storici AZIONARIO disponibili sono circa 1,5 anni, non i 3 anni settimanali richiesti dalla metodologia MSCI; non sono applicati tassi risk-free locali, pesi del Parent Index, regole MSCI di eleggibilità, buffer, limiti per emittente o appartenenza storica. L'universo EU/IT/US non copre il mondo: mancano in particolare mercati come Canada e Giappone. La watchlist italiana include società di dimensione inferiore all'universo tipico MSCI World ed è quindi separata dal ranking Europa+USA. La presenza in cima al radar segnala forza relativa nel campione AZIONARIO, non una probabile inclusione certa in IWMO. I titoli non presenti nell'ETF non vanno interpretati come esclusioni MSCI.


## Audit quantitativo Asia / Nasdaq — snapshot 5 dicembre 2026

Il confronto è stato ricalcolato sul JSON pubblicato in `holdings/asia_quotes.json`, con snapshot IWMO BlackRock del 5 dicembre 2026. Si considerano solo titoli con score proxy disponibile; le corrispondenze sono match con le partecipazioni IWMO correnti, non membership storica MSCI.

| Mercato | Universo con score | Match IWMO | Rank mediano dei match | Top 10% recall / precision | Top 20% recall / precision | Top 30% recall / precision | Spearman score/peso |
|---|---:|---:|---:|---:|---:|---:|---:|
| Australia | 188 | 6 | 15,5 | 50,0% / 15,8% | 83,3% / 13,2% | 100,0% / 10,5% | -0,200 |
| Hong Kong | 86 | 3 | 8 | 100,0% / 33,3% | 100,0% / 16,7% | 100,0% / 11,5% | +0,500 |
| Giappone | 494 | 65 | 104 | 26,2% / 34,0% | 47,7% / 31,3% | 76,9% / 33,6% | +0,102 |
| Nasdaq 100 | 96 | 33 | 19 | 30,3% / 100,0% | 54,5% / 90,0% | 69,7% / 79,3% | -0,055 |
| Cina A-shares | 297 | 0 | n.a. | n.a. / 0,0% | n.a. / 0,0% | n.a. / 0,0% | n.a. |

**Definizioni:** recall = quota di tutti i match IWMO intercettata nel gruppo top; precision = quota di titoli IWMO presenti nel gruppo top. Il rank 1 è il migliore. Spearman misura la correlazione tra score proxy e peso IWMO soltanto per i match del mercato. Per Hong Kong e Australia il campione di match è troppo piccolo per trarre conclusioni robuste; i pesi IWMO dipendono inoltre dai pesi del Parent Index e dai vincoli di replica, non dal solo momentum.

### Interpretazione

- **Nasdaq 100:** sovrapposizione elevata nei primi ranghi: i primi 10 titoli del campione sono tutti presenti in IWMO e 18 dei primi 20 sono presenti. È un segnale descrittivo interessante, ma il Nasdaq 100 non è l'universo Parent MSCI World e non consente di inferire la regola di selezione globale.
- **Giappone:** il proxy arricchisce il gruppo IWMO rispetto alla frequenza di base, ma il rank mediano dei match è 104 su 494. Il momentum proxy da solo non ricostruisce le partecipazioni.
- **Australia e Hong Kong:** risultati promettenti ma campioni troppo piccoli e matching/coverage non sufficienti per validare una regola.
- **Correlazioni score/peso prossime a zero:** il punteggio proxy non spiega il peso finale IWMO. Questo è coerente con il fatto che il peso combina momentum, peso del Parent Index e regole di costruzione/ottimizzazione.

### Controlli di qualità e anomalie

- **MRNA:** il rendimento a 12 mesi del dataset (+937,25%) è estremo, ma non è stato classificato come errore automatico. Le serie storiche pubbliche riportano un prezzo di chiusura di circa 30 USD a fine 2025 e 253,34 USD il 4 dicembre 2026; il movimento è quindi un outlier di mercato effettivo, non una semplice anomalia di parsing. Va mantenuto con un flag di outlier e monitorato, non corretto manualmente. Fonti: [Yahoo Finance – storico MRNA](https://finance.yahoo.com/quote/MRNA/history/) e [Macrotrends – storico Moderna](https://www.macrotrends.net/stocks/charts/MRNA/moderna/stock-price-history).
- **Giappone / TOPIX 500:** il CSV terzo usato dal radar produce 501 righe/titoli, mentre la scheda ufficiale JPX del 30 settembre 2026 riporta 493 componenti. Le date e la costruzione delle liste non sono identiche; il divario di 8 titoli resta da riconciliare prima di considerare il paniere un universo completo. Fonti: [scheda ufficiale JPX TOPIX 500, 30 settembre 2026](https://www.jpx.co.jp/english/markets/indices/factsheets/files/e_002_1_05_fac2_size_TOPIX500.pdf) e [revisione JPX del 7 ottobre 2026](https://www.jpx.co.jp/english/news/6030/20261007-01.html).
- **Conteggio Giappone:** 501 titoli nel paniere acquisito, 494 con storico almeno triennale e 65 match IWMO con score disponibile. Il precedente conteggio di 66 match era superato: per questo snapshot il valore corretto è 65.
- **Cina A-shares:** resta fuori dal confronto di ammissibilità perché mercato emergente; il numero zero non è un risultato del ranking ma un'esclusione di perimetro deliberata.

La pagina `asia.html` ora mostra l'audit per mercato e la colonna Rank proxy nella tabella titoli. La tabella usa gli stessi dati del JSON e calcola recall, precision e Spearman lato browser. L'aggiornamento HTML è stato committato e il deploy Pages è stato successivamente verificato con esito positivo; i run sono consultabili nella cronologia GitHub Actions.


## Estensione quantitativa AZIONARIO — Europa, USA e Italia

Snapshot dati: 5 dicembre 2026; holdings IWMO BlackRock ufficiali scaricati alle 09:11 UTC; serie AZIONARIO aggiornate il 5 dicembre. L'analisi usa i 1.190 titoli con score calcolabile, non solo i candidati non detenuti. I 176 match dichiarati dal processo includono tre titoli senza score utilizzabile: i match effettivamente confrontabili sono 173.

| Universo | Titoli con score | Match IWMO con score | Top 10% recall / precision | Top 20% recall / precision | Top 30% recall / precision |
|---|---:|---:|---:|---:|---:|
| EU | 434 | 52 | 38,5% / 45,5% | 69,2% / 41,4% | 88,5% / 35,1% |
| USA | 491 | 116 | 35,3% / 82,0% | 62,9% / 73,7% | 73,3% / 57,4% |
| EU + USA core | 925 | 168 | 35,7% / 64,5% | 64,9% / 58,9% | 78,6% / 47,5% |
| Italia estesa | 265 | 5 | 20,0% / 3,7% | 40,0% / 3,8% | 100,0% / 6,3% |

Recall = percentuale di tutti i match IWMO intercettati nel gruppo top; precision = percentuale dei titoli del gruppo top che sono match IWMO. I gruppi sono normalizzati separatamente. L'Italia resta una watchlist estesa separata: il campione comprende società di dimensioni molto diverse e non rappresenta il sottoinsieme large/mid cap effettivamente presente nel Parent MSCI World.

### Lettura dei risultati

- **USA:** la precisione del top 10% è 82%; il proxy individua un gruppo molto concentrato di titoli già detenuti. Il risultato è descrittivo e influenzato dalla presenza di grandi società USA nell'universo IWMO.
- **Europa:** il top 30% intercetta 46 dei 52 match (88,5%), ma la precisione scende al 35,1%. Il ranking ha capacità di recupero, ma non basta a distinguere con precisione i titoli selezionati.
- **EU + USA:** il top 20% intercetta 109 dei 168 match con score (64,9%), con precisione 58,9%. È il miglior campione AZIONARIO utilizzabile per l'audit, ma resta limitato da storico breve e universo non coincidente con MSCI World.
- **Italia:** non utilizzare il top ranking per inferire selezioni MSCI; la precisione molto bassa riflette soprattutto l'universo allargato di società italiane, non un giudizio sul mercato italiano.

### Modifica al processo dati

Il builder AZIONARIO è stato aggiornato per assegnare il rango all'intero universo calcolabile, inclusi i titoli già detenuti, e per conservare peso IWMO e nome della partecipazione abbinata. Il nuovo output calcolerà inoltre recall, precision e Spearman tra score proxy e peso IWMO. In precedenza i titoli già detenuti non avevano un rango completo e il peso BlackRock non era conservato nel radar: non era quindi possibile misurare correttamente la relazione score/peso. Il nuovo workflow deve terminare con successo prima che queste metriche aggiornate siano considerate verificate.

### Limite ancora decisivo

AZIONARIO dispone attualmente di circa 1,5 anni di storico; l'audit Asia/Nasdaq usa circa 3 anni di volatilità settimanale. I due punteggi non vanno uniti in un unico ranking globale finché non sono ricalcolati sullo stesso periodo di volatilità, sulla stessa convenzione di prezzi e con tassi risk-free locali. Inoltre mancano Canada, Nuova Zelanda, Singapore e altri segmenti del Parent MSCI World, nonché la membership storica del Parent Index. Il passo tecnico successivo è estendere a 3 anni la serie prezzi AZIONARIO e normalizzare le valute/tassi risk-free, senza presentare i panieri attuali come universo MSCI completo.


### Output aggiornato del builder — 5 dicembre 2026, 11:23 UTC

Il nuovo run ha completato la generazione e la scrittura dei campi aggiuntivi:
- 176 corrispondenze AZIONARIO/IWMO complessive;
- 1.190 titoli con score su 1.242;
- 168 match EU+USA e 5 match Italia con score disponibile (173 confrontabili; 3 match senza score);
- rango completo assegnato anche alle partecipazioni IWMO, non soltanto ai candidati esterni;
- peso ufficiale IWMO conservato per ogni match, così da poter calcolare la correlazione score/peso.

| Universo | Rank mediano dei match | Spearman score/peso IWMO |
|---|---:|---:|
| EU + USA core | 134,5 su 925 | +0,1231 |
| Italia estesa | 74 su 265 | +0,1000 |

La correlazione EU+USA è positiva ma molto debole: il punteggio proxy non spiega il peso finale IWMO. Questo conferma che il peso del Parent Index e le regole di costruzione/replica sono determinanti. MRNA è al rango 3 su 925 nel proxy AZIONARIO, ma pesa 0,32145% nell'ETF: è un esempio concreto del fatto che una posizione molto alta nel momentum non comporta automaticamente un peso elevato.

Il workflow ha generato i dati corretti, ma il primo tentativo di commit ha incontrato un conflitto perché un'altra esecuzione aveva aggiornato contemporaneamente il JSON. È stato aggiunto un passaggio di sincronizzazione del branch prima del calcolo; il run successivo è riuscito. L'ultimo run di generazione è quindi riuscito, non va confuso con il tentativo precedente fallito.


---

## Ricostruzione delle regole MSCI — versione luglio 2025 e chiarimento agosto 2026

### Stato delle fonti

- Il libro MSCI Momentum Indexes Methodology di luglio 2025 documenta le regole applicate dal review di agosto 2025: revisione trimestrale e turnover parziale.
- L'annuncio MSCI del 19 agosto 2026 comunica un chiarimento sul trattamento dei titoli senza Momentum Score negli indici **Momentum Tilt**. Non estendere tale chiarimento all'indice standard MSCI World Momentum seguito da IWMO senza una disposizione esplicita.
- La pagina MSCI del World Momentum Index riporta 347 componenti al 30 novembre 2026. La fotografia BlackRock/IWMO acquisita il 5 dicembre 2026 contiene invece 351 righe Equity. Non sono due universi intercambiabili: IWMO usa replica fisica ottimizzata e può detenere un campione che non coincide uno-a-uno con i componenti dell'indice.

### Regole ufficiali ricostruite

1. **Universo ammissibile:** componenti correnti del Parent Index MSCI World (large e mid cap dei mercati sviluppati). Non l'intero universo delle azioni quotate nei paesi sviluppati.
2. **Prezzi e orizzonti:** rendimenti locali a 6 e 12 mesi, con ultimo mese escluso: prezzo a T-1 rispetto a T-7 e T-13.
3. **Tasso privo di rischio:** sottrazione del tasso monetario a breve termine nella valuta locale, con la serie prevista nell'Appendice IV MSCI per ciascun paese. Per esempio: Euribor 3 mesi per i paesi euro, TONA overnight per il Giappone, Treasury bill 3 mesi per gli USA, AONIA per l'Australia, SARON overnight per la Svizzera e SONIA overnight per il Regno Unito.
4. **Aggiustamento per rischio:** ciascun rendimento in eccesso è diviso per la deviazione standard annualizzata dei rendimenti settimanali locali degli ultimi 3 anni.
5. **Standardizzazione:** z-score separato per 6 e 12 mesi; media 50/50; nuova standardizzazione del composito; winsorization del solo Z finale a +/-3. Il Momentum Score è 1 + Z se Z > 0 e 1 / (1 - Z) se Z < 0.
6. **Selezione:** ranking discendente sullo Z momentum non winsorizzato. Il numero obiettivo di titoli è determinato con l'algoritmo MSCI di copertura della capitalizzazione flottante: riferimento iniziale 30% del Parent, arrotondamenti e soglie minime/massime; il numero è rivalutato trimestralmente secondo le condizioni dell'Appendice I.
7. **Buffer di selezione:** con N titoli obiettivo, priorità ai nuovi titoli entro il primo 50% del ranking; i componenti già presenti sono mantenuti nel buffer fino al rank 1,5N; poi si completa N con i migliori titoli rimanenti.
8. **Pesi teorici:** Momentum Score × peso di capitalizzazione flottante nel Parent Index, normalizzato al 100%, con cap per emittente.
9. **Turnover parziale dal review agosto 2025:** per le posizioni che cambiano peso, il nuovo peso effettivo è peso precedente + 50% × (peso teorico nuovo - peso precedente). Il buffer non si applica alle cancellazioni; dopo l'applicazione si rinormalizza e si riapplica il cap.
10. **Ribilanciamento condizionale:** ogni mese MSCI controlla la volatilità annualizzata del Parent, calcolata sui rendimenti giornalieri degli ultimi 3 mesi. Se l'incremento mensile supera il 95° percentile storico delle variazioni mensili, può scattare un ribilanciamento ad hoc; in quel caso il Momentum usa il solo orizzonte 6 mesi.
11. **Eventi e revisioni Parent:** le cancellazioni dal Parent sono recepite; le nuove aggiunte al Parent in genere non entrano subito nel Momentum Index. Le variazioni del Parent tra review Momentum possono essere neutralizzate secondo la metodologia.

### Cosa possiamo e non possiamo verificare con IWMO

| Elemento | Evidenza disponibile | Valutazione |
|---|---|---|
| Numero componenti indice MSCI World Momentum | 347 al 30/11/2026, pagina MSCI | Ufficiale |
| Holdings del fondo IWMO | 351 Equity nel CSV BlackRock del 05/12/2026 | Ufficiale per il fondo, non per l'indice |
| Metodo del fondo | Replica fisica ottimizzata, benchmark MSCI World Momentum Net | Ufficiale BlackRock |
| Pesi Parent per ogni titolo | Non disponibili nel CSV del fondo | Non ricostruibile dal solo IWMO |
| Membership storica Parent MSCI World | Non disponibile nei nostri panieri AZIONARIO/Asia | Non verificabile |
| Tassi risk-free storici paese per paese | Appendice MSCI identifica i tassi, ma non abbiamo ancora serie storiche complete e sincronizzate | Da acquisire |
| Momentum Score ufficiale per l'intero Parent | Non disponibile nel CSV del fondo | Non ricostruibile integralmente |
| Pesi teorici MSCI e buffer trimestrale | Richiedono universo Parent, pesi flottanti e composizione ufficiale pre/post review | Non verificabili con le sole holdings IWMO |

**Correzione interpretativa fondamentale:** i precedenti valori di recall, precision e Spearman calcolati sui 351 titoli del fondo misurano la sovrapposizione del proxy con il portafoglio fisico IWMO, non la capacità di replicare la selezione o i pesi dell'indice MSCI. La replica ottimizzata può produrre differenze. Da ora in avanti le metriche devono essere denominate ETF holdings overlap, non MSCI index selection accuracy.

### Conseguenze per il progetto

- Conservare il radar AZIONARIO e quello Asia/Nasdaq come strumenti di ricerca candidati, non come replica dell'universo MSCI.
- Non combinare ranking costruiti con storici differenti: il builder AZIONARIO usa al momento circa un anno di volatilità settimanale; il radar Asia usa circa tre anni. Entrambi restano proxy e non sottraggono ancora il risk-free locale.
- Per una replica seria servono: membership storica e corrente del Parent MSCI World, pesi flottanti Parent alla data di review, serie prezzi locali di almeno tre anni, serie dei tassi Appendix IV e date effettive dei review.
- Il dataset BlackRock resta essenziale per verificare la replica del fondo, ma non può sostituire i dati dell'indice MSCI.

### Fonti primarie e documentazione

- MSCI, [Momentum Indexes Methodology — aprile 2025](https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf) (fonte primaria per le formule di punteggio; le modifiche operative successive sono documentate dagli annunci MSCI).
- MSCI, [annuncio ufficiale sulle modifiche da agosto 2025](https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=kiUSObVqj%2Fs%3D).
- MSCI, [chiarimento del 19 agosto 2026 sui Momentum Tilt](https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=FWS5q6euxPk%3D).
- MSCI, [MSCI World Momentum Index — composizione e caratteristiche](https://www.msci.com/indexes/index/703755/msci-world-momentum-index).
- BlackRock, [IWMO — caratteristiche ufficiali, replica ottimizzata e holdings](https://www.ishares.com/uk/individual/en/products/270051/).


### Precisazione sulle versioni documentali e sul fondo

La versione più recente del rulebook MSCI World Momentum risulta indicizzata come **19 agosto 2026** dal catalogo secondario Index Methodology Hub; l'annuncio primario MSCI della stessa data conferma che l'aggiornamento riguarda il trattamento dei punteggi mancanti negli indici Momentum Tilt. La copia consultabile non segnala ulteriori cambiamenti alle regole del World Momentum standard. La usiamo come controllo secondario, mentre le regole di costruzione qui riportate restano ancorate al testo metodologico MSCI e agli annunci primari.

BlackRock indica espressamente per IWMO: benchmark MSCI World Momentum Index (Net), struttura fisica e metodologia ottimizzata. Pertanto la differenza tra 347 componenti dell'indice MSCI (30/11/2026) e 351 posizioni azionarie del fondo (05/12/2026) è compatibile con il campionamento ottimizzato e con date diverse. Le metriche calcolate contro il CSV BlackRock misurano quindi **ETF holdings overlap**, non precisione/recall della selezione MSCI.


---

## 5 dicembre 2026 — audit di precisione sulle regole e disponibilità dati Parent

### Correzioni sostanziali alla prima ricostruzione

1. **Numero di titoli:** MSCI usa un numero fisso di componenti. Non va descritto come un numero ricalcolato liberamente a ogni review trimestrale. L'Appendice I del rulebook aprile 2025 stabilisce l'algoritmo iniziale e le condizioni per la rivalutazione del numero fisso. Il rulebook di aprile 2025 indica rivalutazione semi-annuale; l'annuncio MSCI del 25 luglio 2025 conferma che il ribilanciamento è diventato trimestrale da agosto 2025, ma non dettaglia autonomamente la cadenza aggiornata di rivalutazione di N. Da non inventare: mantenere questo punto in verifica fino all'accesso al rulebook aggiornato completo.
2. **Algoritmo iniziale N:** target 30% della capitalizzazione flottante Parent; se Parent pro forma ha al massimo 25 titoli, selezione di tutti; se il target 30% richiede al massimo 25 titoli, selezione di 25; se tale numero è superiore a 25 ma non supera il 10% dei titoli Parent, selezione del 10% del Parent; altrimenti calcolo del numero necessario per il 30% di copertura. Se il numero supera il 40% del Parent, si riduce fino al 40%; se la copertura scende sotto il 20%, si aumenta N per raggiungere almeno il 20% anche oltre il 40% di copertura numerica. Arrotondamento per eccesso: multipli di 10 se N<100, di 25 se 100<=N<300, di 50 se N>=300.
3. **Rivalutazione di N:** nel testo aprile 2025, a ogni SAIR il numero precedente viene mantenuto salvo: N precedente maggiore del numero Parent pro forma; Parent pro forma con 25 titoli o meno; Parent nel review precedente con meno di 25 titoli; oppure copertura capitalizzazione pro forma con N precedente inferiore al 10%. Negli altri casi N resta invariato. Cadenza dopo l'aggiornamento trimestrale 2025 da verificare sul rulebook corrente.
4. **Buffer selezione:** con N componenti, il corridoio è da N/2+1 a 1,5N. I nuovi titoli con rank entro N/2 hanno priorità; i componenti già presenti nel corridoio vengono mantenuti fino a N; si completa con i migliori rank rimanenti. Esempio ufficiale MSCI: N=500, nuovi entro 250, buffer incumbent 251–750.
5. **Cap emittente:** non applicare meccanicamente il 5% al World Momentum. L'Appendice II del documento aprile 2025 menziona il 5% per broad regional/country e cita esplicitamente ACWI Momentum e USA Momentum; il factsheet ufficiale MSCI World Momentum mostra però il massimo singolo peso 5,22% al 30 aprile 2026 e 5,03% al 30 ottobre 2026. La regola precisa per World Momentum va verificata sul rulebook corrente. Il motore proxy non imporrà il cap del 5% finché non sarà risolto il punto.
6. **Dati mancanti:** il radar conserva separatamente i rendimenti 6m e 12m quando la serie è parziale. Per assegnare un momentum rank comparabile, il proxy richiede entrambi gli orizzonti e la volatilità settimanale minima prevista; non sostituisce un orizzonte mancante con zero. Se manca il 6 mesi, il titolo non è eleggibile per il rank.

### Audit accesso Parent MSCI

- Profilo MSCI World: 1.248 componenti al 30 ottobre 2026.
- Profilo MSCI World Momentum: 347 componenti al 30 novembre 2026.
- Il factsheet Momentum pubblica i primi 10 titoli, i loro pesi nell'indice e i corrispondenti pesi Parent; non l'intero universo.
- MSCI Index Resources dichiara la ricerca per nome dei componenti equity e dei pesi di chiusura.
- La documentazione Index API dichiara endpoint per Index Constituents e Security Master; il Security Master restituisce i dati per cui il chiamante è autorizzato/entitled. Non è stato trovato un feed bulk storico pubblico senza entitlement.
- Snapshot BlackRock IWMO del repository: 384 righe totali, di cui 351 Equity e 33 righe di cash, money market, collateral, FX e futures. Il dato 351 è coerente con la scheda BlackRock di settembre 2026; non è il numero di componenti ufficiali dell'indice.

### Conseguenza operativa

Non possiamo ancora produrre una ricostruzione quantitativa ufficiale del Parent MSCI World: manca il panel storico dei componenti e dei pesi flottanti. Il passo concreto non è allargare ulteriormente AZIONARIO o i panieri Asia/Nasdaq, ma acquisire l'accesso MSCI Index Constituents/Index API oppure ottenere i file storici autorizzati. Nel frattempo i radar restano proxy candidati e le metriche restano ETF holdings overlap.

### Fonti primarie

- MSCI Momentum Indexes Methodology, April 2025: https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf
- MSCI announcement, 25 July 2025: https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=kiUSObVqj%2Fs%3D
- MSCI World Momentum factsheet, 30 October 2026: https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa
- MSCI World Index: https://www.msci.com/indexes/index/990100/msci-world-index
- MSCI Index Resources: https://www.msci.com/indexes/index-resources
- MSCI Index API: https://developer.msci.com/apis/index-api
- BlackRock IWMO: https://www.ishares.com/uk/individual/en/products/270051/


### Vincolo di licenza del portale pubblico MSCI Constituents

Il portale MSCI Equity Index Constituents è accessibile per consultare i pesi di chiusura, ma il testo legale visibile sulla pagina specifica che i dati sono forniti solo per finalità informative e che l'utente può visualizzarli soltanto nella forma presentata. Il testo vieta di usare le informazioni per trading, per verificare/correggere altri dataset o per creare indici; precisa inoltre che la visualizzazione non sostituisce una sottoscrizione ai dati MSCI. Pertanto il portale non è una fonte da automatizzare o riutilizzare per il motore IWMO. Per procedere alla replica quantitativa occorre una licenza/subscription MSCI o un dataset con diritti d'uso equivalenti. Fonti: https://www-cdn.msci.com/web/msci/index-tools/constituents e https://developer.msci.com/apis/index-api.

## Audit empirico iniziale su snapshot ufficiale BlackRock — 5 dicembre 2026

### Correzione della serie storica

L'archivio contiene snapshot dal 27 novembre al 4 dicembre 2026 provenienti da Rebalix. Questi file non riportano `source_status: official_blackrock` e non sono una fonte primaria BlackRock. Il 5 dicembre 2026 è stato acquisito il primo snapshot verificato direttamente dall'API iShares/BlackRock.

- Snapshot ufficiale: 5 dicembre 2026, ore 12:01 UTC.
- Fonte: API iShares, `portfolioId=270051`, stato `official_blackrock`.
- 384 righe complessive: 351 azioni e 33 righe non azionarie.
- I precedenti snapshot Rebalix sono mantenuti come archivio storico di terzi, ma non vengono usati come baseline per calcolare ingressi, uscite o variazioni di peso.
- Non è quindi disponibile, al 5 dicembre, un confronto ufficiale precedente: `comparison_status=first_official_snapshot`. Il report corretto riporta zero ingressi, zero uscite e zero variazioni calcolate, non perché il portafoglio sia rimasto invariato, ma perché manca una baseline ufficiale comparabile.

Il monitor è stato corretto: ora cerca esclusivamente il più recente snapshot precedente con `source_status=official_blackrock` e URL iShares/BlackRock. Anche il foglio Excel "Weight history" usa soltanto snapshot ufficiali; il foglio "Daily raw history" conserva gli archivi precedenti indicando la fonte e lo stato di verifica.

### Primo confronto trasversale fra peso e momentum proxy

Nel primo snapshot ufficiale, le metriche proxy sono disponibili per 183 azioni per i rendimenti a 6/12 mesi e per 181 azioni con rank completo. Limitatamente a questi 181 titoli già presenti nell'ETF:

- Spearman fra peso IWMO e rank momentum proxy: **-0,2797**. Il segno negativo significa che, in media, i titoli con rank migliore tendono ad avere peso più alto; l'associazione è comunque soltanto moderata.
- Esempi che mostrano perché il rank non determina da solo il peso: Micron (MU) pesa 5,2349% con rank proxy 34; AMD pesa 4,1082% con rank 127; Johnson & Johnson pesa 3,1254% con rank 21; ASML pesa 2,2170% con rank 154.

**Limite decisivo:** il rank è calcolato soltanto sul sottoinsieme dei titoli IWMO per i quali Yahoo restituisce dati sufficienti, non sull'universo Parent MSCI World. Il campione è quindi selezionato ex post sulle partecipazioni correnti e soffre di survivorship/selection bias. Il coefficiente non prova la formula di ponderazione MSCI né quella di ottimizzazione BlackRock; è una descrizione del solo campione osservato.

### Stato della fase empirica

1. È stato eliminato il confronto improprio tra archivi Rebalix e snapshot ufficiali.
2. Il primo snapshot ufficiale costituisce il punto zero della serie comparabile.
3. Il monitor giornaliero continuerà ad archiviare snapshot ufficiali e dal prossimo snapshot ufficiale potrà misurare ingressi, uscite e delta peso senza mescolare fonti.
4. Per distinguere ribilanciamenti da drift di mercato occorrerà osservare più date e confrontare variazioni di peso con i rendimenti dei titoli; una variazione di peso giornaliera non equivale automaticamente a un acquisto o a una vendita.

Run di verifica del monitor: 47517371344, concluso con successo il 5 dicembre 2026.


## Audit quotazioni e copertura Yahoo — 5 dicembre 2026, ore 15:13 UTC

La mappatura dei simboli è stata corretta usando l'ISIN e il listing effettivamente interrogabile su Yahoo Finance, senza assumere che il prefisso ISIN coincida sempre con la borsa di negoziazione.

- STMicroelectronics (ISIN NL0000226223): Yahoo Milano `STMMI.MI` scelto come serie primaria in EUR; Parigi `STMPA.PA` è una quotazione alternativa in EUR. Il ticker statunitense `STM` è NYSE, non Nasdaq.
- Roche Holding (CH0012032113): `RO.SW`, non `ROG.SW`.
- Hong Kong: CK Hutchison `0001.HK`; Techtronic `0669.HK`; Swire Pacific A `0019.HK`; SITC `1308.HK`; Wharf REIC `1997.HK`; CK Infrastructure `1038.HK`.

Dopo la correzione e il nuovo fetch ufficiale BlackRock:
- 351 azioni nell'ETF;
- 350 con rendimenti completi 6m e 12m;
- 348 con momentum rank completo;
- 1 titolo con storico parziale: Magnum Ice Cream (`MICC.AS`), rendimento 6m +41,90%, senza finestra 12m sufficiente;
- 2 titoli con entrambi i rendimenti ma senza volatilità settimanale minima per il rank: Sandisk (`SNDK`) e Kioxia (`285A.T`). Non si inventa una volatilità triennale per serie più giovani.

Il codice conserva le metriche parziali ma calcola il rank soltanto quando entrambi gli orizzonti 6m/12m e la volatilità sono disponibili. Questo evita di attribuire artificialmente metà punteggio a un orizzonte mancante. L'assenza di un rank per i tre casi sopra è quindi una scelta metodologica esplicita, non un errore di mapping.

Run monitor #22: 47534821490, success. Run monitor #23: 47534885079, success. Pages build/deploy: 47534884900, success.


## Audit movimenti e attribuzione peso — nuova fase operativa

Dal successivo snapshot ufficiale il confronto non si limiterà al delta percentuale di peso. Il monitor calcola anche:

1. **Variazione quantità:** confronto delle azioni detenute (campo BlackRock Nominal) tra due snapshot con lo stesso ISIN. La variazione di quantità è un proxy di attività del fondo, non una conferma di un ordine: può riflettere split, fusioni, conversioni o altri eventi societari.
2. **Flusso stimato:** variazione quantità moltiplicata per il valore implicito corrente per azione (Market Value / Nominal). È una stima nella valuta di valorizzazione del feed, non un flusso contabile certificato.
3. **Peso drift-only:** per i titoli azionari presenti in entrambi gli snapshot, il valore unitario implicito è usato per stimare il peso che si sarebbe osservato mantenendo invariate le quantità. Il confronto è normalizzato sul solo gruppo di azioni continuative.
4. **Residuo attivo:** differenza tra peso osservato e peso drift-only normalizzati. Aiuta a distinguere la variazione dovuta al movimento del prezzo da quella associata a una variazione della quantità o ad altri fattori. Non è una misura perfetta di acquisto/vendita e non include gli ingressi/uscite nel denominatore del gruppo continuativo.

I report e il workbook espongono separatamente delta peso, delta quantità e residuo oltre il drift. Nessuna inferenza di trading viene fatta se manca un precedente snapshot ufficiale comparabile. La prima serie ufficiale è iniziata il 5 dicembre 2026: gli snapshot Rebalix restano esclusi.

## Regola del segnale a 6 mesi quando manca il 12 mesi

La metodologia MSCI Momentum Indexes di aprile 2025, sezione 2.2, specifica che quando il rendimento a 12 mesi manca viene usato il solo rendimento a 6 mesi; se manca il 6 mesi, il Momentum Value non viene calcolato e il titolo non è eleggibile. Il proxy IWMO segue questa distinzione, ma resta limitato dalle quotazioni Yahoo, dal risk-free locale non integrato e dall'assenza del Parent storico. Fonte: https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf.


## Verifica implementazione segnale 6m-only e attribuzione peso — 5 dicembre 2026

Il run monitor #25 (47535367095) ha completato con successo il calcolo e l'archivio. Il successivo run #26 (47535475595) ha completato con successo anche l'esposizione del metodo momentum nel mapping e la correzione del collegamento univoco per ISIN nel calcolo drift-only.

Snapshot ufficiale aggiornato alle 15:19:13 UTC:
- 351 azioni;
- 346 con ranking proxy completo;
- 5 senza volatilità settimanale minima di 156 osservazioni: Sandisk, Kioxia, Galderma, Astera Labs e Magnum Ice Cream;
- nessun titolo classificato 6m-only in questo snapshot: Magnum ha un rendimento 6m, ma non ha ancora volatilità sufficiente. La regola 6m-only è implementata per i casi in cui il 6m e la volatilità siano disponibili e il 12m manchi.

Il confronto ufficiale più recente è tra 15:18:06 e 15:19:13 UTC. Risultato: nessun ingresso, nessuna uscita, nessuna variazione di peso sopra 0,01 punti, nessuna variazione di quantità e nessun residuo drift-adjusted sopra 0,01 punti. È un confronto intraday di circa un minuto, non un test di ribilanciamento giornaliero.

Run monitor #25: 47535367095, success. Run monitor #26: 47535475595, success.


## Verifica copertura holdings ufficiali — 5 dicembre 2026, 15:21 UTC

Snapshot BlackRock/iShares ufficiale del 5 dicembre 2026 alle 15:21:17 UTC:
- 384 righe complessive: 351 equities e 33 righe non azionarie.
- Prezzi/rendimenti a 6 mesi disponibili per 351/351 equities; rendimenti a 12 mesi per 350/351.
- Volatilità settimanale triennale (156 osservazioni richieste) disponibile per 346/351.
- Ranking proxy valido per 346/351 equities (98,6%).
- Cinque titoli senza volatilità sufficiente e quindi senza rank: SNDK (Sandisk), 285A.T (Kioxia), GALD.SW (Galderma), ALAB (Astera Labs), MICC.AS (Magnum Ice Cream).
- Tutti i 346 titoli classificabili usano 6m+12m. La regola 6m-only è implementata, ma in questo snapshot non c'è un titolo con 12m mancante e volatilità triennale valida: MICC.AS non ha entrambe le condizioni complete.

### Limite del confronto turnover attuale

Gli ultimi due snapshot ufficiali disponibili sono del 5 dicembre alle 15:19:13 e 15:21:17 UTC, distanti circa 2,1 minuti. Il confronto non rileva ingressi, uscite, variazioni di quantità o residui oltre il drift; questo risultato descrive soltanto quell'intervallo intraday e **non** dimostra assenza di turnover tra sedute. Per la prima analisi effettiva servono snapshot ufficiali su giornate diverse, preferibilmente consecutivi e con orari comparabili.

Il radar candidati AZIONARIO e quello Asia/Nasdaq restano separati dal ranking delle holdings: i loro score non sono comparabili direttamente e non sono segnali di inclusione MSCI.


---

## Ricostruzione strategia IWMO — selezione, punteggio e ponderazione (5 dicembre 2026)

### Sintesi esecutiva

IWMO non applica una selezione discrezionale autonoma di BlackRock: il benchmark dichiarato è **MSCI World Momentum Index (Net)**. La regola pubblica di selezione e ponderazione è quindi quella MSCI. BlackRock dichiara per il fondo una replica **fisica ottimizzata**: il portafoglio effettivo può differire dalla composizione e dai pesi dell'indice. Di conseguenza, non si deve descrivere il peso osservato nell'ETF come una decisione discrezionale BlackRock né come una traduzione esatta del Momentum Score.

### 1. Universo di partenza

- L'universo eleggibile è costituito dai componenti dell'indice Parent MSCI World alla data di riferimento: azioni large e mid cap dei mercati sviluppati.
- Non è l'intero universo mondiale, non include automaticamente ogni titolo quotato e non coincide con gli universi di ricerca AZIONARIO o Asia/Nasdaq.
- Per ricostruire la selezione occorrono membership e pesi flottanti storici del Parent MSCI World, non soltanto le holdings IWMO.

### 2. Come viene misurato il momentum

Per le revisioni ordinarie MSCI usa prezzi locali e due orizzonti che escludono l'ultimo mese:

- 6 mesi: prezzo a T-1 / prezzo a T-7 - 1, meno il tasso privo di rischio locale.
- 12 mesi: prezzo a T-1 / prezzo a T-13 - 1, meno il tasso privo di rischio locale.
- Ogni rendimento è diviso per la volatilità annualizzata della serie dei rendimenti settimanali locali su tre anni.
- I due segnali risk-adjusted sono standardizzati separatamente in z-score, combinati 50% / 50%, e il composito viene nuovamente standardizzato.
- Lo Z finale è winsorizzato a +/-3 e trasformato in Momentum Score: 1+Z se Z>0; 1/(1-Z) se Z<0.
- Se manca il 12 mesi, MSCI consente di usare il solo 6 mesi. Se manca il 6 mesi, il titolo non riceve un Momentum Value e non è eleggibile.

Il rank di selezione usa lo Z-score non winsorizzato; il Momentum Score winsorizzato è usato per ponderare. Non confondere le due grandezze.

### 3. Come vengono scelti i titoli

- MSCI ordina in modo decrescente i componenti del Parent per Z-score momentum non winsorizzato.
- L'indice Momentum seleziona un numero obiettivo prefissato di titoli; il numero è determinato con le regole MSCI di copertura della capitalizzazione flottante e non è una semplice soglia di score scelta ad hoc.
- A parità di Z-score, prevale il titolo con peso maggiore nel Parent.
- I buffer riducono il turnover: con N titoli obiettivo, i nuovi candidati con rank entro il primo 50% di N hanno priorità; i componenti già presenti possono essere mantenuti nel corridoio fino a 1,5N; si completa poi il numero N con i migliori titoli rimanenti.
- Le regole di corporate action e le modifiche del Parent fuori dalle review limitano ulteriormente le entrate/uscite tra una revisione e l'altra.

### 4. Come vengono determinati i pesi teorici dell'indice

La formula MSCI pubblicata è:

`Peso grezzo_i = Momentum Score_i × Peso flottante_i nel Parent MSCI World`

I pesi grezzi vengono normalizzati al 100% e sottoposti alle regole di cap per emittente applicabili all'indice specifico. Quindi il peso non dipende dal solo momentum: combina **forza del momentum e dimensione flottante relativa nel Parent**. Due titoli con Momentum Score simile possono avere pesi molto diversi se il loro peso nel Parent è diverso.

Non applicare automaticamente un cap del 5% al MSCI World Momentum: nel rulebook aprile 2025 il 5% è esplicitato per alcuni indici broad regional/country (tra cui ACWI Momentum e USA Momentum), non come regola generale dimostrata per World Momentum. Il limite specifico va verificato sulla versione metodologica applicabile.

### 5. Frequenza e mitigazione del turnover

- BlackRock indica per IWMO una frequenza di ribilanciamento trimestrale.
- MSCI ha reso trimestrale la revisione Momentum dall'Index Review di agosto 2025.
- Dalla stessa review è stata introdotta l'implementazione parziale del turnover: variazioni di peso e aggiunte sono applicate a metà strada tra peso corrente e peso pro-forma, per ridurre il turnover.
- Il rulebook aprile 2025 contiene ancora in alcuni passaggi riferimenti alla precedente cadenza semestrale: per frequenza e calendario operativo prevalgono l'annuncio MSCI del 25 luglio 2025 e la documentazione aggiornata applicabile.
- Il rulebook descrive inoltre un possibile ribilanciamento condizionale ad hoc: il trigger è monitorato mensilmente sulla volatilità a tre mesi del Parent; se l'aumento mensile supera la soglia storica del 95° percentile, può scattare una revisione straordinaria. In tale revisione il punteggio usa il solo momentum a 6 mesi. Non va confuso con il normale review trimestrale.

### 6. Perché i pesi del fondo possono differire da quelli MSCI

BlackRock dichiara per IWMO:
- benchmark: MSCI World Momentum Index (Net);
- struttura: fisica;
- metodologia di replica: ottimizzazione.

Pertanto occorre mantenere distinti tre livelli:
1. **Indice Parent:** peso flottante di ogni titolo nell'MSCI World.
2. **Indice Momentum:** selezione MSCI e peso teorico derivato da Momentum Score × peso Parent, con normalizzazione, buffer, cap e turnover parziale.
3. **ETF IWMO:** holdings e pesi effettivi implementati da BlackRock tramite replica ottimizzata, soggetti anche a liquidità, costi, tracking, operatività e caratteristiche del fondo.

Il numero di holdings dell'ETF non deve essere forzato a coincidere con il numero di componenti pubblicato per l'indice alla stessa data: prima si verificano data, definizione di holding, righe non azionarie e campionamento ottimizzato.

### 7. Protocollo empirico per capire la ponderazione osservata

Per ogni review trimestrale, quando saranno disponibili dati autorizzati e sincronizzati:

1. Ricostruire l'universo Parent alla data di selezione, con ISIN, prezzi locali, pesi flottanti e tassi risk-free.
2. Calcolare 6m, 12m, volatilità triennale settimanale, z-score e Momentum Score secondo la versione metodologica vigente.
3. Ricostruire ranking, numero N, buffer, peso pro-forma MSCI e applicazione del turnover parziale.
4. Abbinare l'indice pro-forma e l'indice effettivo ai due snapshot ufficiali BlackRock più vicini alla review.
5. Confrontare peso teorico MSCI e peso IWMO per ISIN; misurare copertura, tracking difference per titolo, errore assoluto e correlazione.
6. Separare il drift da prezzo dalle variazioni di quantità e dalle operazioni stimate; trattare split, fusioni e conversioni come corporate action, non come trading automatico.
7. Analizzare separatamente le differenze persistenti per titolo: possono riflettere ottimizzazione del fondo e non una diversa valutazione del momentum.

### 8. Cosa possiamo e non possiamo concludere oggi

**Documentato da fonti primarie**
- La formula MSCI del momentum risk-adjusted, gli orizzonti 6/12 mesi, l'esclusione dell'ultimo mese, il risk-free locale, la volatilità settimanale triennale, la combinazione 50/50, la trasformazione dello score, il ranking, i buffer e la formula di ponderazione.
- Il passaggio alla review trimestrale e l'implementazione parziale del turnover da agosto 2025.
- BlackRock dichiara benchmark MSCI World Momentum Net, replica fisica e metodologia ottimizzata.

**Inferenza da verificare sui dati**
- Quanto del peso effettivo di ciascuna azione dipenda dal peso Parent, dal Momentum Score e dall'ottimizzazione.
- Se gli scostamenti tra indice e ETF siano persistenti e quali vincoli operativi li spieghino.
- Se un proxy indipendente possa anticipare entrate/uscite prima degli annunci MSCI.

**Non dimostrabile con le sole holdings IWMO**
- La graduatoria completa dei candidati esclusi.
- Il Momentum Score ufficiale di ogni titolo del Parent.
- I pesi pro-forma MSCI storici e il contributo separato di ogni vincolo.
- La formula proprietaria di ottimizzazione del portafoglio BlackRock.

### 9. Regole per il motore IWMO del repository

- Chiamare il calcolo interno **Momentum proxy**, mai Momentum Score ufficiale MSCI.
- Chiamare le metriche confrontate con le holdings **ETF holdings overlap**, mai accuratezza della selezione MSCI.
- Non usare i titoli già detenuti come unico universo per validare il ranking: genera selezione ex post e survivorship bias.
- Non usare il peso IWMO corrente come sostituto del peso Parent MSCI.
- Non attribuire a BlackRock una decisione attiva quando il dato deriva dalla formula dell'indice o da una differenza di replica ottimizzata.
- Conservare sempre versione della metodologia, data di osservazione, fonte, valuta, ISIN e stato di qualità dei dati.

### Fonti primarie

- MSCI, *MSCI Momentum Indexes Methodology*, aprile 2025: https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf
- MSCI, conclusioni della consultazione su frequenza e turnover, 14 febbraio 2025: https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=vXBeNkI7Sxg%3D
- MSCI, aggiornamento della metodologia con efficacia da agosto 2025, 25 luglio 2025: https://app2.msci.com/webapp/index_ann/DocGet?pub_key=kiUSObVqj%2Fs%3D
- MSCI, profilo MSCI World Momentum Index: https://www.msci.com/indexes/index/703755/msci-world-momentum-index
- BlackRock, scheda ufficiale IWMO: https://www.blackrock.com/it/consulenti/products/270051/ishares-msci-world-momentum-factor-ucits-etf



## Radar Momentum — matrice completa IWMO, snapshot 5 dicembre 2026

È stata aggiunta la pagina pubblica `momentum.html`, che legge direttamente `holdings/latest.json` e mostra la matrice di tutti i componenti azionari: peso IWMO, momentum 6/12 mesi, volatilità settimanale triennale, Z-score e Momentum Score proxy, rank e copertura dei dati. La tabella è filtrabile per ticker/nome/settore e ordinabile; il grafico mette in relazione Z-score e peso.

### Copertura e lettura dei dati

- Snapshot holdings ufficiale: 5 dicembre 2026; ultima seduta disponibile dei prezzi: 4 dicembre 2026.
- 351 titoli azionari; 346 con momentum proxy calcolabile (98,6% per numero di titoli); 5 con storico insufficiente: SNDK, 285A/Kioxia, GALD, ALAB e MICC.
- Le date dei rendimenti riportate intorno al 3–5 novembre sono intenzionali: la metodologia MSCI esclude l'ultimo mese rispetto alla data di revisione. La volatilità usa fino a 156 rendimenti settimanali.
- Il rank è calcolato soltanto sul sottoinsieme dei titoli già presenti in IWMO con dati disponibili; non rappresenta il rank sull'universo Parent MSCI World.
- Correlazione descrittiva tra rank proxy e peso IWMO nello snapshot: circa -0,10. Non è una misura causale e non prova che il peso sia indipendente dal momentum.

### Limiti e prossimi controlli

Il proxy non sottrae i tassi risk-free locali, usa la sola coorte IWMO per la standardizzazione e non dispone dei pesi storici del Parent Index. Per ricostruire la selezione occorre ampliare il campione a tutti i componenti MSCI World, inclusi i non detenuti, e associare i pesi Parent alla data di revisione. Per spiegare i pesi dell'ETF occorre inoltre separare il peso teorico dell'indice dallo scostamento dovuto alla replica fisica ottimizzata. I cinque titoli senza storico non ricevono score o rank fittizi.

Fonte metodologica: [MSCI Momentum Indexes Methodology, aprile 2025](https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf); aggiornamento a ribilanciamento trimestrale e turnover parziale dal review di agosto 2025: [annuncio MSCI del 25 luglio 2025](https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=kiUSObVqj%2Fs%3D).

## Ricostruzione Parent MSCI World — motore proxy avviato il 5 dicembre 2026

È stato aggiunto un motore indipendente (parent_universe.py) e una pagina dedicata (parent.html), con workflow feriale parent-universe.yml.

### Fonte dell'universo

- Fonte primaria: holdings ufficiali iShares dell'ETF SWDA, prodotto 251882.
- SWDA replica il MSCI World e fornisce una base investibile di circa 1.250 azioni, con ticker, ISIN, settore e peso.
- Questa fonte è un **proxy del Parent Index**, non il file ufficiale MSCI: la replica fisica ottimizzata di SWDA e i suoi pesi possono differire dai componenti e dai pesi float-adjusted dell'indice.
- Il motore richiede almeno 800 titoli azionari e una somma dei pesi compresa tra 95% e 105%; se il download è incompleto, interrompe l'esecuzione.

### Ricostruzione quantitativa preliminare

- Recupera prezzi rettificati Yahoo Finance per l'intero universo, in blocchi per ridurre errori e limiti di richiesta.
- Calcola rendimenti locali a 6 e 12 mesi escludendo l'ultimo mese e volatilità settimanale annualizzata su tre anni.
- Standardizza i segnali risk-adjusted sull'universo SWDA disponibile, combina 6m/12m al 50%, ristandardizza, winsoriza a +/-3 e applica la trasformazione dello score MSCI.
- Ordina i titoli e seleziona fino a 347 score positivi, coerentemente con il numero di componenti pubblicato da MSCI per MSCI World Momentum al 30 novembre 2026.
- Calcola un peso provvisorio come peso SWDA per Momentum Score, normalizzato al 100%, e lo confronta con il peso effettivo IWMO tramite ISIN.

### Limiti espliciti del modello attuale

Il modello applica:
- pesi non capped e scenario alternativo con cap ipotetico del 5% per emittente;
- una selezione pura top-347 e una variante con priorità ai primi 50% dei rank e mantenimento dei componenti IWMO correnti entro la fascia rank 150% del target.

Restano da implementare o verificare:
1. tassi risk-free locali per paese secondo l'Appendice IV MSCI;
2. file e pesi float-adjusted ufficiali MSCI World Parent;
3. conferma dell'applicabilità del cap 5% al MSCI World Momentum: l'Appendice II 2025 elenca esplicitamente ACWI Momentum e USA Momentum, non MSCI World;
4. lista ufficiale dei componenti prima della revisione, necessaria per simulare il buffer senza usare la composizione IWMO corrente;
5. turnover mitigation parziale del 50% sui pesi, distinta dal buffer di selezione;
6. ottimizzazione e tracking del fondo IWMO.

Il modello non va presentato come replica ufficiale o previsione certa delle prossime entrate. È un test di ricostruzione quantitativa. Il numero 347 è il conteggio corrente pubblicato per MSCI World Momentum al 30 novembre 2026, non una garanzia che la metodologia mantenga sempre quel numero.

### Validazione necessaria

Il workflow ha scaricato 1.214 azioni SWDA con peso complessivo 99,757% e ha calcolato il momentum su 1.131 titoli. La selezione pura ha intercettato 267 dei 350 titoli IWMO riconosciuti per ISIN e il 79,11% del peso IWMO. La variante buffer proxy intercetta 308 titoli e l'88,28% del peso IWMO. I pesi sono disponibili sia senza cap sia con cap ipotetico del 5%.

Il workflow deve inoltre dimostrare di riuscire a:
- scaricare almeno 800 titoli SWDA e pesi coerenti;
- ottenere copertura prezzi significativa;
- produrre ranking e pesi senza errori;
- confrontare per ISIN i titoli selezionati con IWMO;
- pubblicare i dati e i limiti in modo trasparente.

Se il proxy SWDA mostra scostamenti persistenti, il passaggio successivo è recuperare il file ufficiale MSCI Parent e le serie risk-free per valuta.
### Primo confronto quantitativo con cap e buffer (snapshot 5 dicembre 2026) — storico preliminare

**Attenzione:** questa tabella è stata calcolata con prezzi Yahoo rettificati per dividendi e con un cap ipotetico del 5%; non va usata come risultato finale della ricostruzione MSCI World. È conservata solo come confronto storico delle prime prove. La valutazione aggiornata è nelle sezioni point-in-time al 30 settembre e revisione novembre, calcolate con prezzi Close non rettificati e senza cap 5% nel modello principale.

Il primo output ha prodotto i seguenti risultati, con scenario senza cap e scenario con cap ipotetico del 5%. La variante buffer è stata calcolata usando le partecipazioni IWMO correnti come proxy dei componenti precedenti; i numeri vanno quindi letti come sensibilità, non come replica storica MSCI. Nota: l'Appendice II MSCI April 2025 cita esplicitamente ACWI Momentum e USA Momentum come esempi di indici con cap 5%; non elenca esplicitamente MSCI World. Per IWMO non assumiamo quindi che il 5% sia confermato.

| Indicatore | Selezione pura top 347 | Buffer proxy |
|---|---:|---:|
| Titoli selezionati | 347 | 347 |
| Titoli in comune con IWMO | 267 | 308 |
| Quota dei 350 titoli IWMO riconosciuti | 76,3% | 88,0% |
| Peso IWMO intercettato | 79,11% | 88,28% |
| Peso modello assegnato ai titoli in comune | 85,37% | 90,61% |
| Correlazione pesi modello/IWMO sui titoli in comune (scenario cap 5%) | 0,896 | 0,877 |
| Errore assoluto medio (punti percentuali) | 0,107 | 0,106 |
| RMSE (punti percentuali, scenario cap 5%) | 0,276 | 0,289 |

La selezione pura ha una buona coerenza dei pesi sui titoli che intercetta, ma lascia fuori circa un quinto del peso effettivo IWMO. La variante buffer migliora molto la copertura dei componenti e del peso, come ci si aspetta quando si considera la persistenza dei titoli già presenti; tuttavia usa la composizione IWMO corrente per simulare il precedente paniere e non è quindi un test predittivo indipendente.

Tra le differenze più rilevanti: AMD è al rank proxy 388 e rientra nella variante buffer, mentre ASML è al rank 641 e resta fuori. Il confronto con i primi dieci del MSCI World Momentum pubblicati da MSCI al 30 novembre 2026 mostra che il modello puro non replica ancora la selezione ufficiale: intercetta alcuni nomi importanti, ma non AMD/ASML e non riproduce le stesse concentrazioni. I risultati sono coerenti con la necessità di introdurre tassi risk-free locali, pesi ufficiali del Parent Index e componenti ufficiali precedenti alla revisione.

Il modello cap applica il limite del 5% raggruppando le classi tramite normalizzazione del nome dell'emittente. Questa aggregazione è una proxy tecnica e deve essere verificata su emittenti multi-classe prima di considerare definitivi i pesi.
Per confronto, nello scenario **senza cap** la correlazione dei pesi sui titoli in comune scende a 0,714 per la selezione pura e 0,696 per la variante buffer; l'errore assoluto medio sale rispettivamente a 0,135 e 0,132 punti percentuali, mentre l'RMSE sale a 0,631 e 0,604. Il cap ipotetico migliora nettamente l'allineamento numerico, ma questo non prova che sia la regola applicata al MSCI World: può anche compensare altri errori del proxy.

Top pesi nel modello puro con cap 5%: Apple 5,00%, Eli Lilly 4,03%, Micron 3,71%, Visa 3,34%, Johnson & Johnson 3,12%. Nel portafoglio IWMO effettivo, i pesi maggiori sono Micron 5,23%, AMD 4,11%, Exxon 3,17%, Johnson & Johnson 3,13% e Apple 2,78%. Il modello non intercetta AMD nella selezione pura; la variante buffer lo recupera al rank 387. ASML resta fuori al rank 641, pur essendo tra i primi dieci del MSCI World Momentum pubblicato da MSCI al 30 novembre 2026.

Questi risultati indicano che il buffer di selezione è decisivo per spiegare la permanenza dei titoli, ma il confronto con l'indice ufficiale richiede ancora tassi risk-free, pesi float-adjusted del Parent Index e componenti ufficiali precedenti alla revisione.
 
### Prima ricostruzione storica verificabile — Top 10 MSCI (aprile–novembre 2026)

È stata aggiunta la pagina `reviews.html` e l'archivio `holdings/msci_top10_history.json`, basati esclusivamente su pubblicazioni MSCI:
- 30 aprile 2026: 350 componenti; Top 10 Broadcom, Nvidia, Micron, Alphabet A/C, ASML, AMD, GE Vernova, Lam Research e Intel.
- 30 ottobre 2026: 347 componenti; Top 10 Micron, AMD, ExxonMobil, Johnson & Johnson, ASML, Alphabet A/C, Cisco, Intel e Applied Materials.
- 30 novembre 2026: 347 componenti; Top 10 Micron, AMD, Johnson & Johnson, Alphabet A, ExxonMobil, ASML, Alphabet C, Cisco, Intel e Royal Bank of Canada.

Risultato osservabile:
- Aprile → ottobre: 6 titoli su 10 restano nei Top 10. Micron passa dal 3,72% al 5,03%; AMD dall'1,95% al 4,17%. Entrano nei Top 10 ExxonMobil, J&J, Cisco e Applied Materials; escono Broadcom, Nvidia, GE Vernova e Lam Research.
- Ottobre → novembre: 9 titoli su 10 restano nei Top 10; Applied Materials viene sostituita da Royal Bank of Canada.

Questa è una prima validazione di rotazione e pesi della fascia più importante, **non** una ricostruzione dell'intero indice: i factsheet pubblici mostrano i Top 10, non tutti i 347/350 componenti. La pagina distingue esplicitamente le assenze dal Top 10 dalle uscite effettive dall'indice.

### Disponibilità dello storico completo

La documentazione MSCI descrive il servizio Constituent History come dataset storico ampio, ma è un prodotto su licenza; l'Index API permette di richiedere i componenti storici solo nei limiti dei diritti concessi al cliente. Non va quindi simulata una disponibilità pubblica di tutti i componenti storici. Per il fondo IWMO, la pagina iShares mostra invece date storiche selezionabili (tra cui 31 dicembre 2025 e 30 settembre 2026). Il vecchio endpoint AJAX provato dal workflow restituisce HTML, non i dati storici. È stato quindi aggiunto un tentativo sul nuovo endpoint documentale BlackRock (`get-fund-document`) per il workbook storico; il risultato deve essere verificato dal log e dalla presenza del file `holdings/snapshots/20251231.json`.

Fonti: MSCI factsheet 30 aprile 2026 (`https://www.msci.com/documents/10199/255599/msci-world-momentum-index-usd-gross.pdf`); MSCI factsheet 30 ottobre 2026 (`https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa`); MSCI index page (`https://www.msci.com/indexes/index/703755/msci-world-momentum-index`); MSCI Constituent History (`https://www.msci.com/www/product-documentation/msci-constituent-history/0163808536`).

 
### Controllo incrociato: Top 10 ufficiale MSCI 30 novembre vs rank Parent proxy 5 dicembre

La pagina `reviews.html` ora abbina i dieci componenti ufficiali MSCI del 30 novembre al ranking proxy SWDA calcolato il 5 dicembre. Il modello top-347 intercetta solo 5 dei 10 nomi:
- intercettati: Micron (rank 69), Johnson & Johnson (43), ExxonMobil (174), Cisco (337), Royal Bank of Canada (42);
- non intercettati: AMD (388), ASML (641), Intel (935), Alphabet A (1.057), Alphabet C (1.061).

È un risultato insufficiente per usare oggi il ranking proxy come previsione delle prossime revisioni. La mancata selezione di AMD e ASML è particolarmente rilevante perché sono rispettivamente il secondo e il sesto peso del Top 10 MSCI al 30 novembre. Le differenze possono derivare da SWDA proxy vs Parent MSCI ufficiale, assenza del risk-free locale, ricostruzione delle serie prezzo/valuta e differenze di universo o data di osservazione. Il modello va migliorato prima di essere usato per anticipare ingressi/uscite.

 
### Ricostruzione delle holdings storiche iShares — primo test completo

Il nuovo endpoint documentale BlackRock `get-fund-document` ha permesso di recuperare due snapshot storici ufficiali del fondo:
- 31 dicembre 2025: 380 righe totali, di cui 348 azioni;
- 30 settembre 2026: 383 righe totali, di cui 350 azioni;
- 5 dicembre 2026: 384 righe totali, di cui 351 azioni.

Le righe storiche includono anche liquidità, FX, futures e collateral. Il CSV espone i pesi percentuali arrotondati a valori interi (somma 69% nel 2025 e 74% nel settembre 2026), perciò il motore conserva il peso riportato ma usa il Market Value per ricostruire una distribuzione normalizzata al 100% delle posizioni pubblicate. I pesi storici usati nei confronti sono quindi proxy relativi, non pesi ufficiali NAV precisi. Il CSV storico non espone ISIN: il matching è per ticker, con nome normalizzato come fallback.

Confronto delle sole azioni:
| Intervallo | Azioni iniziali | Azioni finali | Mantenute | Uscite | Nuove | Mantenute % |
|---|---:|---:|---:|---:|---:|---:|
| 31/12/2025 → 30/09/2026 | 348 | 350 | 128 | 220 | 222 | 36,78% |
| 30/09/2026 → 05/12/2026 | 350 | 351 | 239 | 111 | 112 | 68,29% |
| 31/12/2025 → 05/12/2026 | 348 | 351 | 79 | 269 | 272 | 22,70% |

Il confronto settembre–dicembre è il più utile per il prossimo audit: circa il 68% dei titoli azionari presenti a fine settembre è ancora presente il 5 dicembre; 111 titoli sono usciti e 112 sono entrati. Il peso attuale dei titoli mantenuti è circa 79,10%, mentre i nuovi titoli rappresentano circa il 20,46% del peso corrente. I numeri sono basati su holdings ETF, non sulla lista ufficiale dei componenti MSCI; possono includere effetti di ottimizzazione, campionamento e differenze di data.

Un controllo indipendente di coerenza: il Top 10 del portafoglio iShares al 30 settembre 2026 condivide 9 titoli su 10 con il Top 10 dell'indice MSCI World Momentum al 30 ottobre 2026. L'unica differenza nella fascia dei primi dieci è Lam Research nel portafoglio iShares contro Cisco nel Top 10 MSCI. Questo sostiene la qualità del proxy holdings, pur non trasformandolo nella composizione ufficiale dell'indice.

La dashboard `holdings.html` ora espone il turnover storico per le sole azioni; `reviews.html` confronta i Top 10 ufficiali MSCI con la fotografia iShares di settembre e con il rank Parent proxy corrente.

 
### Chiarimento decisivo sulla metodologia MSCI aggiornata (luglio 2025)

Il PDF ufficiale MSCI di luglio 2025 chiarisce due meccanismi distinti, che non vanno confusi:

1. **Buffer di selezione per rank (3.1.1):** si dà priorità ai primi 50% del numero obiettivo; poi si mantengono i componenti precedenti che ricadono nella fascia di rank dal 50% al 150% del target; se non si raggiunge il numero obiettivo, si completa seguendo il rank. Per un target 347, il modello usa priorità sui primi 174 e buffer fino al rank 521.
2. **Turnover buffer sui pesi (3.1.2):** per un titolo mantenuto o aggiunto, se il peso passa da x a y, il peso effettivo pro forma è x + (y-x)/2. Le cancellazioni non beneficiano del buffer. Dopo il buffer, i pesi sono normalizzati al 100%, quindi si applica l'eventuale issuer cap previsto per l'indice.

La revisione è trimestrale: febbraio, maggio, agosto e novembre. Il modello `parent_universe.py` resta una ricostruzione statica; la nuova pipeline `review_nov2026.py` applica entrambi i meccanismi separatamente e usa lo snapshot iShares del 30 settembre come proxy dei componenti e dei pesi precedenti alla revisione di novembre.

**Issuer cap:** l'Appendice II del PDF luglio 2025 cita esplicitamente il cap del 5% per MSCI ACWI Momentum e MSCI USA Momentum. Non elenca MSCI World Momentum. Perciò il modello principale MSCI World non applica il cap 5%; la colonna cap 5% della dashboard Parent resta una sensibilità, non una regola assunta. La documentazione non permette di affermare che il cap 5% sia applicato a MSCI World Momentum.

La pipeline di novembre usa:
- Parent SWDA storico al 30 novembre 2026;
- prezzi locali fino a T-1 mese, per il ranking della revisione;
- 347 componenti come numero obiettivo pubblicato da MSCI al 30 novembre;
- holdings IWMO del 30 settembre come proxy del paniere precedente;
- holdings IWMO del 5 dicembre come portafoglio effettivo successivo alla revisione;
- confronto tra selezione pura, buffer di rank e buffer di rank più turnover parziale del 50%.

Limiti residui: il paniere precedente e i pesi sono holdings ETF, non componenti/pesi ufficiali MSCI; SWDA è proxy del Parent; mancano i tassi risk-free locali e l'ottimizzazione del fondo. La pipeline è quindi un test storico controllato, non una replica ufficiale.
Fonte metodologia: https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250725.pdf

 
### Ricostruzione point-in-time al 30 settembre 2026

È stata eseguita una seconda prova usando il Parent SWDA storico al 30 settembre 2026 e i prezzi Yahoo disponibili fino a quella data, confrontando la selezione con le holdings IWMO dello stesso giorno. Il modello non applica il cap 5% e usa il numero di 350 azioni effettivamente detenute dal fondo come proxy del numero di componenti dell'indice.

| Indicatore | Risultato |
|---|---:|
| Azioni Parent SWDA | 1.249 |
| Momentum calcolabile | 1.120 (89,7%) |
| Azioni IWMO effettive | 350 |
| Titoli selezionati coincidenti | 247 |
| Precisione / copertura titoli | 70,57% |
| Peso IWMO intercettato | 85,37% |
| Correlazione pesi sui titoli comuni | 0,939 |
| Errore assoluto medio | 0,115 pp |
| RMSE | 0,233 pp |
| Sovrapposizione Top 10 | 6/10 |

La ricostruzione è promettente sui pesi e intercetta l'86,67% del peso effettivo, ma manca ancora circa il 29% dei titoli. Non è un test predittivo: confronta modello e portafoglio alla stessa data. Il nuovo test novembre 2026, che usa il paniere precedente di settembre e applica il buffer di rank e il turnover parziale del 50%, è la prova più importante per misurare la capacità di ricostruire una revisione.

 
### Ricostruzione della revisione di novembre 2026 con entrambe le regole MSCI

Il calcolo point-in-time è riuscito con Parent SWDA storico al 30 novembre 2026 e prezzi fino a T-1 mese. Sono stati usati 1.213 titoli Parent, 1.099 con momentum calcolabile e 516 con Z-score positivo. Il target è 347 componenti, come pubblicato da MSCI al 30 novembre. Per il paniere precedente è stato usato l'ETF IWMO al 30 settembre (350 azioni); per il confronto finale l'ETF al 5 dicembre (351 azioni).

| Indicatore | Selezione pura | Buffer rank | Buffer rank + turnover 50% |
|---|---:|---:|---:|
| Titoli in comune con IWMO | 291 | 315 | 315 |
| Precisione | 83,86% | 90,78% | 90,78% |
| Copertura dei titoli IWMO | 83,14% | 90,00% | 90,00% |
| Peso IWMO intercettato | 91,39% | 95,17% | 95,17% |
| Correlazione pesi | 0,665 | 0,667 | 0,875 |
| Errore assoluto medio | 0,145 pp | 0,140 pp | 0,063 pp |
| RMSE | 0,750 pp | 0,726 pp | 0,358 pp |
| Top 10 comune | 7/10 | 7/10 | 8/10 |

Il rank buffer recupera 24 titoli rispetto alla selezione pura. Dei 350 componenti azionari precedenti, 238 rientrano nella selezione buffer e 112 sono esclusi. I valori riportati sono quelli dell'output finale archiviato con prezzi locali Close non rettificati. La regola di turnover parziale migliora sensibilmente l'allineamento dei pesi: la correlazione sale a 0,875 e l'errore assoluto medio scende a 0,063 punti.

Resta un errore evidente: Apple pesa circa 8,67% nel modello post-buffer contro 2,78% nel fondo effettivo. Il modello sovrastima quindi alcuni titoli a grande capitalizzazione (Apple circa 8,78% contro 2,78% effettivo) e non replica ancora i pesi ufficiali. Possibili cause residue: peso SWDA invece di float-adjusted MSCI, assenza dei tassi risk-free locali, proxy ETF per il paniere e pesi precedenti, campionamento/ottimizzazione di iShares.

Il risultato è la prova più forte finora a favore della metodologia combinata: il solo momentum non basta; il buffer di rank spiega la permanenza dei titoli e il turnover parziale del 50% spiega una parte importante della variazione dei pesi. Non è ancora una replica MSCI perché il Parent, il paniere precedente e i pesi precedenti non sono quelli ufficiali dell'indice.

 
### Evento straordinario da considerare nello storico 2026

MSCI ha annunciato il 20 aprile 2026 che il MSCI World Momentum Index aveva soddisfatto le condizioni per un ribilanciamento condizionale ad hoc. L'annuncio riguarda direttamente il parent index del MSCI World Momentum EU PAB Index, il cui ribilanciamento condizionale è diventato effettivo il 1° maggio 2026; per l'indice EU PAB è stato inoltre modificato il turnover budget a 40% per evitare infeasibility nell'ottimizzazione.

Questo evento è rilevante per interpretare il confronto 31/12/2025 → 30/09/2026: il turnover elevato in quel periodo non va attribuito soltanto alle tre revisioni trimestrali ordinarie. La ricostruzione novembre 2026 parte invece dallo snapshot del 30 settembre, successivo alla revisione di agosto, e modella il passaggio alla revisione ordinaria di novembre. Non abbiamo identificato in questa verifica un annuncio ad hoc analogo per settembre–novembre 2026; la pipeline non simula comunque il trigger di volatilità, che resta un controllo separato da implementare.
Fonte: https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=lBYJEVMXckc%3D

 
### Correzione del price input (5 dicembre 2026)

La verifica puntuale della metodologia MSCI luglio 2025 (sezioni 2.2.1–2.2.2) conferma che il momentum usa **local price returns**, non total returns. Le prime simulazioni Yahoo di questo audit usavano `auto_adjust=True`, che rettifica i prezzi per i dividendi. Questa impostazione non è coerente con il dato di prezzo locale descritto da MSCI. I risultati storici al 30 settembre sono stati ricalcolati su Close non rettificata e la tabella precedente riporta già i nuovi valori.

Sono stati corretti `monitor_holdings.py`, `parent_universe.py`, `historical_model.py` e `review_nov2026.py` per usare `auto_adjust=False` e la colonna Close non rettificata. I risultati point-in-time al 30 settembre sono stati ricalcolati con Close non rettificata e sono riportati nella tabella aggiornata. I risultati della revisione novembre sono stati calcolati con la stessa correzione, ma l'archivio JSON/CSV e la pagina pubblica sono ancora in fase di aggiornamento a causa di un conflitto Git nel passaggio di commit.

 
### Verifica del ribilanciamento condizionale per novembre 2026

L'Appendice III MSCI prevede un controllo mensile: confronto della volatilità annualizzata a 3 mesi del Parent Index con il mese precedente; il trigger scatta se la variazione supera il 95° percentile storico. In caso di trigger si usa soltanto il momentum a 6 mesi, anziché la combinazione 6m/12m.

È stato calcolato un controllo proxy con URTH (ETF iShares MSCI World), Close non rettificata, dal 2012 al 30 novembre 2026:
- soglia 95° percentile delle variazioni mensili di volatilità: **36,26%**;
- variazione novembre 2026: **-5,55%**, quindi **nessun trigger**;
- verifica aprile 2026: **+39,12%**, sopra soglia, coerente con l'annuncio ufficiale MSCI del ribilanciamento condizionale di aprile.

Il test sostiene l'uso della combinazione ordinaria 6m/12m nella ricostruzione di novembre. URTH resta un proxy con storico più breve dell'indice MSCI World; la verifica definitiva richiederebbe la serie ufficiale dell'indice.

 
### Allineamento della finestra di volatilità

È stata inoltre allineata la finestra della volatilità: i rendimenti settimanali dei tre anni terminano alla stessa data T-1 mese usata per i prezzi del momentum, invece di includere l'ultimo mese successivo. Questo evita di usare informazioni più recenti per la volatilità rispetto a quelle usate per i rendimenti 6m/12m. I workflow stanno ricalcolando le serie con questa correzione e con i tassi risk-free locali.
