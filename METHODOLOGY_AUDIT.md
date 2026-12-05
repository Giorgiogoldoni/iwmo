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

Il calcolo esistente in `monitor_holdings.py` è esplicitamente un proxy basato sui titoli disponibili e sui dati Yahoo; non deve essere etichettato come Momentum Score ufficiale MSCI né usato per spiegare le esclusioni.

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

La pagina `asia.html` ora mostra l'audit per mercato e la colonna Rank proxy nella tabella titoli. La tabella usa gli stessi dati del JSON e calcola recall, precision e Spearman lato browser. L'aggiornamento HTML è stato committato; il deploy Pages non è stato ancora confermato da un run associato al commit.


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
