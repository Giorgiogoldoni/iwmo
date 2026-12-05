# IWMO — ricostruzione empirica MSCI World Momentum
**Data:** 5 dicembre 2026  
**Data indice di riferimento:** 30 novembre 2026 (benchmark ufficiale consultato)  
**Fonte holdings IWMO:** snapshot storico BlackRock del 30 novembre 2026; precedente snapshot 30 settembre 2026  
**Data prezzi del modello Parent:** prezzi locali fino al 30 ottobre 2026 circa, coerenti con il mese di esclusione previsto dal calcolo al review del 30 novembre; snapshot holdings Parent SWDA al 30 novembre 2026  
**Fonte proxy Parent:** SWDA, snapshot storico BlackRock al 30 novembre 2026  
**Stato:** modello indipendente; non replica ufficiale MSCI.

## 1. Correzione metodologica importante

La nota preliminare `MOMENTUM_WEIGHT_AUDIT_20261205.md` misurava la correlazione tra il momentum calcolato sui soli titoli IWMO correnti e i pesi del fondo. Il risultato (+0,133) non era una verifica adeguata della metodologia MSCI: il paniere era già selezionato e mancava il Parent Index. Non va interpretato come prova che il momentum abbia poca influenza sui pesi dell'indice.

La metodologia MSCI è cambiata nel luglio/agosto 2025: la revisione è trimestrale e introduce l'implementazione parziale del turnover. Il peso pro-forma deriva dal peso di capitalizzazione nel Parent Index moltiplicato per il Momentum Score; la documentazione di prodotto/filing consultata descrive un limite del 5% per emittente e un buffer del 50% sulla variazione di peso. Nel modello il cap è applicato come assunzione operativa; l'identificazione dell'emittente è inferita dai nomi normalizzati e non da un anagrafico ufficiale MSCI. Le regole di mantenimento riducono il turnover: non basta ordinare i titoli correnti e prendere meccanicamente i primi N.

## 2. Formula MSCI da ricostruire

- Universo: componenti dell'MSCI World Parent Index.
- Momentum a 6 e 12 mesi, escludendo l'ultimo mese.
- Sottrazione del tasso privo di rischio locale.
- Aggiustamento per volatilità: deviazione standard annualizzata dei rendimenti settimanali locali su tre anni.
- Standardizzazione dei segnali a 6 e 12 mesi, combinazione 50/50 e standardizzazione finale; winsorization del punteggio Z a +/-3.
- Trasformazione del punteggio: (1+Z) se Z è positivo; (1/(1-Z)) se Z è negativo.
- Selezione con buffer di ranking; ribilanciamento trimestrale.
- Peso di partenza: peso di capitalizzazione Parent x Momentum Score; limite per emittente e turnover buffer secondo le regole applicabili.

Fonti metodologiche: [annuncio MSCI del 25 luglio 2025](https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=kiUSObVqj%2Fs%3D), [metodologia MSCI Momentum Indexes](https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf), [filing SEC sul metodo di selezione e ponderazione](https://www.sec.gov/Archives/edgar/data/1100663/000119312526481977/d81844d497k.htm).

## 3. Ricostruzione storica della revisione di novembre: snapshot BlackRock puntuale

Il workflow `IWMO November 2026 Review Reconstruction` è terminato con esito **success** il 5 dicembre 2026. Questa volta il portafoglio IWMO da spiegare è lo snapshot storico ufficiale BlackRock **al 30/11/2026**, non la fotografia corrente del 5 dicembre né il precedente file Rebalix. Il precedente portafoglio è lo snapshot IWMO BlackRock al 30/09/2026; il Parent è SWDA storico BlackRock al 30/11/2026.

- Snapshot IWMO 30/11: 398 righe complessive, 352 azioni, 352 ISIN mappati; peso azionario 97,87% del valore del portafoglio.
- Parent SWDA storico: 1.211 azioni; prezzi/momentum validi per 1.126 titoli.
- Numero target: 347, corrispondente al factsheet ufficiale MSCI World Momentum al 30/11/2026.
- Tassi risk-free: copertura del 95,99% del peso Parent; 0,75% senza mapping.
- Portafoglio IWMO precedente 30/09: 349 posizioni azionarie uniche dopo arricchimento ISIN; 342 trovano corrispondenza nel Parent storico, 7 restano fuori dal Parent proxy.

### Confronto delle tre varianti

| Variante | Match IWMO | Precisione | Recall | Peso IWMO catturato | Corr. pesi | MAE | RMSE | Top-10 IWMO |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Selezione pura per ranking | 297 | 85,59% | 84,38% | 90,98% | 0,936 | 0,088 p.p. | 0,220 p.p. | 7/10 |
| Ranking + buffer | 324 | 93,37% | 92,05% | 96,31% | 0,929 | 0,088 p.p. | 0,228 p.p. | 7/10 |
| Ranking + buffer + turnover parziale 50% | 324 | **93,37%** | **92,05%** | **96,31%** | **0,986** | **0,033 p.p.** | **0,095 p.p.** | **9/10** |

La variante con turnover parziale 50% migliora nettamente la ricostruzione dei pesi: correlazione 0,9858 e MAE 0,0326 punti percentuali, contro 0,9293 e 0,0882 p.p. del solo buffer. Il buffer cattura il 96,31% del peso effettivo del fondo e abbina 324 delle 352 azioni IWMO.

Il buffer mantiene 243 posizioni del portafoglio IWMO precedente (30/09/2026); 200 sarebbero rientrate anche nella selezione pura. 99 posizioni precedenti rappresentate nel Parent non vengono mantenute. I conteggi sono per chiave titolo, con ISIN e ticker+exchange, non per righe grezze.

### Principali pesi del modello con turnover parziale

| Titolo | Peso modello | Peso IWMO 30/11 |
|---|---:|---:|
| MU | 5,00% | 4,80% |
| AMD | 4,39% | 3,62% |
| JNJ | 3,04% | 3,24% |
| XOM | 2,88% | 3,21% |
| AAPL | 2,88% | 2,87% |
| LLY | 2,75% | 2,81% |
| ASML | 2,30% | 2,18% |
| INTC | 2,18% | non presente |
| CSCO | 1,80% | 1,79% |
| PANW | 1,61% | 1,64% |

I primi dieci del modello condividono 9 titoli con i primi dieci pesi dell'ETF IWMO; rispetto ai primi dieci ufficiali MSCI la sovrapposizione è 7/10. Il modello non coincide con il benchmark: il fondo ha replica ottimizzata e il Parent SWDA resta una proxy dei pesi flottanti MSCI.

Il vecchio file `holdings/snapshots/20261130.json` proveniva da Rebalix e non era uno snapshot BlackRock verificato; è stato conservato, senza perdita di dati, in `holdings/legacy/rebalix_20261130.json`. La ricostruzione usa ora `holdings/snapshots/20261130.json` con provenienza `official_blackrock_historical`.

## 5. Test indipendente già disponibile nel repository

Il file `holdings/parent_universe.json` contiene una ricostruzione SWDA-come-proxy, basata su 1.214 azioni del Parent investibile; prezzi/momentum disponibili per 1.130. Non è il file ufficiale MSCI e non va presentato come tale. Inoltre, il modello corrente usa prezzi con data momentum massima 5 novembre: il confronto con la fotografia MSCI al 30 novembre è indicativo e non perfettamente sincronizzato.

La precedente analisi esplorativa del Parent corrente, distinta dalla ricostruzione storica appena completata, produceva:

| Indicatore | Risultato |
|---|---:|
| Titoli selezionati dal modello | 347 |
| Titoli modello presenti nel fondo IWMO | 316 |
| Peso IWMO coperto dai 316 abbinamenti | 90,00% |
| Peso modello attribuito ai 316 abbinamenti | 91,86% |
| Correlazione peso modello / peso IWMO sui 316 | **0,884** |
| Errore assoluto medio (MAE) | **0,105 punti percentuali** |
| RMSE | **0,282 punti percentuali** |

Questa è una verifica molto più informativa del semplice confronto momentum/peso: mostra che un modello che combina peso Parent, score momentum e buffer riesce a ricostruire una parte ampia della distribuzione dei pesi del fondo.

**Ma attenzione:** il confronto è con i pesi dell'ETF IWMO, non con i pesi ufficiali completi dell'indice MSCI. Il fondo può usare replica ottimizzata, avere liquidità/derivati e presentare differenze di data e tracking. I 316 abbinamenti non certificano la correttezza dei 347 componenti ufficiali.

## 4. Controllo dei primi dieci — modello storico aggiornato

Il modello storico con turnover parziale condivide **7/10** titoli con i primi dieci ufficiali MSCI al 30 novembre (MU, AMD, JNJ, XOM, ASML, INTC, CSCO) e **9/10** con i primi dieci pesi del fondo IWMO osservati al 30 novembre. Il confronto con il fondo è più alto perché la ricostruzione usa gli holdings IWMO precedenti come proxy del buffer: non è una validazione indipendente del benchmark.

La lista ufficiale MSCI resta il controllo esterno più importante; per validare i pesi completi occorrono le constituent weights ufficiali e non soltanto i primi dieci.

## 6. Cosa spiega i pesi

Il risultato storico di novembre sostiene una struttura a più stadi, non una semplice ponderazione per momentum:

1. Il Momentum Score influenza la selezione e il tilt.
2. La capitalizzazione flottante del Parent determina la base dimensionale.
3. Il codice applica uno scenario di cap del 5% per emittente, ma la sua applicabilità specifica all'MSCI World Momentum non è stata dimostrata. Il filing SEC citato in precedenza descrive un indice Parent che esclude gli Stati Uniti e non costituisce prova sufficiente per trasferire quel limite all'MSCI World Momentum. Il cap va quindi trattato come ipotesi da testare, non come regola accertata; anche il raggruppamento degli emittenti è approssimato perché usa nomi normalizzati.
4. I buffer di ranking e il turnover parziale mantengono parte delle posizioni e dei pesi precedenti.
5. La replica effettiva del fondo può differire dall'indice e può mostrare pesi ETF superiori al cap teorico dell'indice per effetto di campionamento e differenze di data/composizione.

Esempi del modello storico di novembre con turnover parziale rispetto allo snapshot IWMO 30/11: AAPL 2,88% stimato contro 2,87%; MU 5,00% contro 4,80%; AMD 4,39% contro 3,62%; JNJ 3,04% contro 3,24%. Le differenze maggiori sono un invito a migliorare il Parent proxy e la ricostruzione del buffer, non a intervenire sui pesi reali.

## 7. Limiti e prossime verifiche

- SWDA è un proxy investibile, non il file completo dei componenti e dei pesi float-adjusted MSCI World.
- Il calcolo momentum usa prezzi fino al mese precedente al review; il Parent è uno snapshot SWDA proxy e non i dati ufficiali float-adjusted MSCI.
- La vecchia ricostruzione esplorativa del 30 settembre (file `historical_model_20260930.json`) non sottrae i tassi risk-free locali e non implementa buffer o turnover parziale; è stata superata dal nuovo `review_sep2026.json`.
- Il buffer usa gli holdings IWMO del trimestre precedente come proxy dei componenti e dei pesi MSCI; non è il vero elenco ufficiale MSCI al review precedente.
- La copertura prezzi è di 1.126 su 1.211 titoli nel modello di novembre; i tassi risk-free coprono il 95,99% del peso Parent, con 0,75% senza mapping. Per Giappone, Svizzera e Australia sono usate serie proxy. In settembre la copertura prezzi è stata 1.144 su 1.247 e quella dei tassi 95,07% del peso Parent.
- Il confronto pesi fondo/modello di novembre è cross-sectional su una singola revisione e non è un backtest storico né una prova di causalità.
- La ricostruzione `review_nov2026.py` è stata eseguita con successo; il matching ISIN/ticker/nome è stato corretto. Restano da verificare il mapping delle share class, il raggruppamento degli emittenti per il cap, i pesi flottanti Parent e il confronto con le constituent weights ufficiali MSCI.

## 7.1 Controllo storico legacy al 30 settembre 2026: superato dalla ricostruzione corretta

Nel repository è presente anche `holdings/historical_model_20260930.json`. È utile come controllo esplorativo, ma non costituisce una seconda validazione della metodologia aggiornata:

| Metrica | Ricostruzione 30/09/2026 |
|---|---:|
| Titoli Parent proxy | 1.249 |
| Momentum valido | 1.120 |
| Titoli IWMO effettivi | 350 |
| Titoli abbinati tra selezione e IWMO | 247 |
| Precisione / recall | 70,57% |
| Peso IWMO intercettato | 85,37% |
| Correlazione pesi sui match | 0,939 |
| MAE / RMSE | 0,115 / 0,233 punti percentuali |
| Top-10 in comune | 6/10 |

Questa versione usa rendimenti di prezzo Yahoo, non sottrae il tasso risk-free locale e non applica issuer cap, buffer di ranking o turnover parziale. Inoltre il peso stimato di AAPL arriva al 10,07%, segnale che la ponderazione non è ancora vincolata dalle regole che stiamo cercando di ricostruire. Il buon valore di correlazione sui soli titoli abbinati non compensa la precisione di selezione più bassa né rende il test comparabile a novembre.

**Conclusione:** questa vecchia ricostruzione non è omogenea e non va usata come risultato di settembre. È stata superata dalla ricostruzione point-in-time corretta descritta nelle sezioni 7.4–7.7, che usa il Parent SWDA storico, il precedente snapshot IWMO, i tassi risk-free, il buffer e il turnover parziale.

Al momento della prima stesura non risultava nel repository lo snapshot IWMO del 30 giugno 2026. È stato successivamente recuperato direttamente dall'endpoint storico BlackRock e archiviato in `holdings/snapshots/20260630.json`, insieme allo snapshot SWDA in `holdings/parent_snapshots/20260630.json`. Questo rende possibile una ricostruzione della revisione di settembre con componenti e pesi effettivi del trimestre precedente.

## 7.2 Cap emittente: ipotesi ancora aperta

La metodologia MSCI Momentum di aprile 2025 rimanda all'Appendice II per i limiti per emittente; gli esempi espliciti del 5% citati in quella sezione non autorizzano da soli a concludere che il medesimo cap si applichi all'MSCI World Momentum. Il filing SEC precedentemente utilizzato riguarda un indice il cui Parent esclude gli Stati Uniti: non è una fonte diretta per il benchmark World. Anche il factsheet MSCI al 30 ottobre 2026 mostra un peso massimo del 5,03%, ma questo dato descrittivo non basta a identificare la regola di cap.

È stato eseguito un test di sensibilità ripetibile: stessa selezione, stesso buffer e stesso turnover parziale del 50%, cambiando soltanto il cap emittente.

| Review | Scenario | Correlazione pesi | MAE | RMSE | Top-10 |
|---|---|---:|---:|---:|---:|
| 30/09/2026 | Nessun cap | 0,9811 | 0,0505 p.p. | 0,1538 p.p. | 9/10 |
| 30/09/2026 | Cap 5% | **0,9907** | **0,0375 p.p.** | **0,0855 p.p.** | 9/10 |
| 30/11/2026 | Nessun cap | 0,8882 | 0,0636 p.p. | 0,3344 p.p. | 8/10 |
| 30/11/2026 | Cap 5% | **0,9858** | **0,0326 p.p.** | **0,0950 p.p.** | **9/10** |

Il cap al 5% migliora la corrispondenza dei pesi in entrambe le revisioni; l'effetto è particolarmente marcato a novembre. Poiché selezione, buffer e turnover restano invariati, il miglioramento è attribuibile alla redistribuzione dei pesi dopo il cap nel modello. Questo **rafforza l'ipotesi empirica** che un limite per emittente sia presente nella costruzione del portafoglio, ma non dimostra che MSCI applichi esattamente il 5% all'MSCI World Momentum: la replica ottimizzata dell'ETF e il raggruppamento degli emittenti per nome possono produrre un effetto simile.

L'audit ripetibile è salvato in `holdings/issuer_cap_scenario_audit.json`; il codice è `audit_issuer_cap_scenarios.py`. I risultati con cap 5% restano uno scenario modellistico finché non viene reperita una regola MSCI esplicita per questo indice.

## 7.3 Verifica archivio holdings IWMO (file Excel)

È stato ispezionato il workbook `holdings/IWMO_holdings_history.xlsx` con un audit automatico. Il foglio `Daily raw history` contiene 11.501 righe, ma la provenienza distingue chiaramente:

| Provenienza | Righe | Date / interpretazione |
|---|---:|---|
| BlackRock storico ufficiale | 763 | 31/12/2025: 380 righe; 30/09/2026: 383 righe |
| BlackRock corrente ufficiale | 8.832 | acquisizioni del 05/12/2026, ripetute durante la giornata; non sono snapshot trimestrali storici distinti |
| Legacy non verificato | 1.905 | cinque fotografie 27/11, 30/11, 02/12, 03/12 e 04/12/2026; fonte terza parte, non utilizzabile come storico ufficiale |

Le due fotografie storiche ufficiali contenute nel workbook coprono rispettivamente il 99,96% e il 99,99% del peso, con 367 e 369 ticker unici. Il foglio `Weight history` contiene una sola colonna data (05/12/2026): non è un archivio di pesi trimestrali. Lo snapshot 30/06/2026 è stato quindi recuperato separatamente dall'endpoint storico BlackRock, non dal workbook.

L'audit del workbook è salvato in `holdings/iwmo_history_workbook_audit.json`; lo script ripetibile è `inspect_iwmo_history_workbook.py`. Il controllo della query `asOfDate` nelle URL BlackRock ha confermato che le uniche date storiche ufficiali archiviate sono `20251231` e `20260930`.

**Conseguenza metodologica:** non sostituire le date mancanti con le cinque fotografie legacy e non usare il 31/12/2025 come se fosse il precedente portafoglio trimestrale del 30/06/2026. Il dato mancante è stato recuperato: IWMO 30/06/2026 contiene 354 azioni, con peso azionario 99,735% ricalcolato dal valore di mercato e 342 ISIN mappati; SWDA 30/06/2026 contiene 1.283 azioni, con pesi Parent normalizzati sul valore di mercato e 1.196 ISIN mappati. I pesi `Weight (%)` originari del CSV sono arrotondati all'intero e sono conservati separatamente, non usati per il modello.

## 7.4 Dati di input della ricostruzione settembre 2026

Con gli snapshot ufficiali del 30/06/2026 e 30/09/2026 disponibili, è stato creato `review_sep2026.py` e il workflow GitHub Actions `IWMO September 2026 Review Reconstruction`. Il test usa:
- IWMO al 30/09/2026 come portafoglio da spiegare;
- IWMO al 30/06/2026 come insieme e pesi precedenti per buffer e turnover;
- SWDA storico al 30/09/2026 come proxy del Parent, recuperato dallo stesso endpoint BlackRock;
- prezzi locali disponibili fino al mese precedente il review e tassi risk-free con finestra storica adeguata.

Per il numero target di componenti è stato usato **347**, valore della più vicina scheda ufficiale MSCI World Momentum disponibile (30/10/2026). Non è stato reperito il factsheet primario del 30/09: 347 resta quindi un proxy, non il numero certo di componenti a settembre. Una fonte terza riporta 351, valore mantenuto come controllo esterno. Il workflow è stato completato con matching corretto; le metriche sono riportate nella sezione 7.7. La ricostruzione resta proxy perché SWDA non coincide con i pesi float-adjusted ufficiali MSCI.

## 7.5 Confronto effettivo IWMO: 30 giugno vs 30 settembre 2026

Il recupero degli snapshot ufficiali BlackRock consente anche un confronto diretto del portafoglio del fondo (non dell'indice teorico):

| Dato | 30/06/2026 | 30/09/2026 |
|---|---:|---:|
| Righe azionarie | 354 | 350 |
| Ticker unici | 352 | 349 |
| Peso delle azioni sul NAV, secondo i valori di mercato | 99,74% | 99,64% |

Matching per ticker ed exchange: 254 titoli comuni, 96 presenti a settembre ma non a giugno, 100 presenti a giugno ma non a settembre. La chiave exchange-specific evita di confondere simboli riutilizzati da società diverse (per esempio MRK, ROP, SAN e SU). Questi numeri descrivono il portafoglio effettivo dell'ETF a replica ottimizzata: **non sono il turnover dell'indice MSCI**, né provano che tutte le entrate/uscite siano state decise nella revisione trimestrale.

Variazioni di peso più rilevanti fra i titoli comuni (punti percentuali del fondo):

| Titolo | 30/06 | 30/09 | Variazione |
|---|---:|---:|---:|
| Micron (MU) | 7,35% | 5,54% | -1,81 |
| AMD | 3,35% | 4,62% | +1,27 |
| Caterpillar (CAT) | 2,62% | 1,79% | -0,84 |
| Lam Research (LRCX) | 2,84% | 2,01% | -0,83 |
| GE Vernova (GEV) | 2,03% | 1,38% | -0,65 |
| Corning (GLW) | 1,33% | 0,67% | -0,65 |
| Applied Materials (AMAT) | 2,49% | 2,00% | -0,49 |
| Alphabet A (GOOGL) | 2,28% | 2,70% | +0,42 |

L'osservazione è interessante: il peso di MU è sceso di circa 1,81 punti, mentre AMD è salito di circa 1,27 punti. Per interpretare questi movimenti occorre separare rendimento del titolo, variazione della capitalizzazione flottante, ribilanciamento dell'indice e ottimizzazione/negoziazione del fondo. La sola differenza dei pesi non permette di attribuire tutto al momentum o al turnover MSCI.

## 7.6 Controllo qualità del matching: collisioni ticker

Il primo output della ricostruzione settembre è stato messo in quarantena prima di usarne le metriche. Il controllo ha trovato collisioni reali nei simboli globali: per esempio `MRK` identifica sia Merck & Co (NYSE) sia Merck (Xetra); `ROP` può identificare Roche (SIX) o Roper Technologies (NASDAQ); `SAN`, `SU`, `1928` e altri ticker sono anch'essi riutilizzati in mercati diversi. Il matching per solo ticker produceva associazioni errate e poteva anche assegnare prezzi Yahoo della società sbagliata.

La versione aggiornata di `review_sep2026.py` usa ISIN quando disponibili, arricchisce gli ISIN storici con corrispondenze esatte ticker+nome dal Parent universe e dal precedente snapshot IWMO, usa ticker+exchange e accetta ticker/nome solo quando non ambigui. Per i prezzi, un ticker ambiguo non riceve automaticamente un simbolo Yahoo generico. È stata inoltre corretta la normalizzazione degli spazi nella funzione che raggruppa le classi dello stesso emittente per il limite di peso.

Per il numero target, la ricostruzione usa provvisoriamente **347 componenti**, il valore della più vicina scheda ufficiale MSCI World Momentum disponibile (30 ottobre 2026; [factsheet MSCI](https://www.msci.com/documents/10199/904e031c-94e4-4dbc-a314-7c373446dffa#page=2)). Non è una conferma del numero esatto al 30 settembre: la scheda di settembre non è stata reperita. Il dato terzo di 351 componenti al 30 settembre resta un controllo esterno, non il parametro base.

**Conseguenza:** le metriche della prima esecuzione di settembre (precisione, recall, peso catturato e turnover) sono state scartate. Il workflow aggiornato con matching ISIN/exchange e prezzi senza fallback ambiguo è terminato con successo; i risultati validati nei limiti del proxy sono riportati nella sezione 7.7.

## 7.7 Risultato ricostruzione settembre 2026 dopo correzione matching

Il workflow aggiornato è terminato con successo il 05/12/2026. Parametri: data di osservazione 30/09/2026; Parent SWDA storico BlackRock (1.247 azioni); 1.144 titoli con momentum valido; combinazione 50/50 dei segnali 6 e 12 mesi; volatilità settimanale a 3 anni; 347 componenti come proxy provvisorio dal più vicino factsheet ufficiale MSCI (30/10/2026). Il numero esatto di componenti MSCI al 30/09 non è stato reperito.

Il matching è stato corretto con ISIN arricchiti, ticker+exchange e alias non ambigui. Tre simboli restano senza prezzo affidabile (`MRK`, `ADP`, `SU`), quindi non sono stati forzati su un ticker Yahoo generico. Copertura dei tassi risk-free: 95,07% del peso Parent; 0,80% non coperto.

| Scenario | Titoli selezionati | Match IWMO | Precisione | Peso IWMO catturato | Corr. pesi | MAE | Top 10 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Selezione pura | 347 | 245 | 70,61% | 82,16% | 0,961 | 0,088 p.p. | 6/10 |
| Buffer di ranking | 347 | 274 | 78,96% | 90,41% | 0,959 | 0,088 p.p. | 8/10 |
| Buffer + turnover parziale 50% | 347 | 274 | 78,96% | 90,41% | **0,991** | **0,038 p.p.** | **9/10** |

La variante con turnover parziale 50% migliora soprattutto la ricostruzione dei pesi: correlazione 0,991 e MAE 0,0375 punti percentuali, contro 0,959 e 0,088 p.p. del solo buffer. La selezione con buffer cattura il 90,41% del peso effettivo IWMO, pur identificando 274 delle 349 posizioni azionarie uniche del fondo. La sovrapposizione fra i primi dieci pesi stimati e quelli effettivi IWMO è 9 su 10.

| Titolo | Peso modello con turnover 50% | Peso IWMO 30/09 |
|---|---:|---:|
| MU | 5,00% | 5,54% |
| AMD | 4,59% | 4,62% |
| INTC | 3,34% | 3,09% |
| ASML | 3,01% | 2,70% |
| Alphabet A (GOOGL) | 2,81% | 2,70% |
| Apple (AAPL) | 2,75% | non presente |
| Lam Research (LRCX) | 2,55% | 2,01% |
| Johnson & Johnson (JNJ) | 2,35% | 2,41% |
| Applied Materials (AMAT) | 2,31% | 2,00% |
| Alphabet C (GOOG) | 2,19% | 2,14% |

Il buffer mantiene 233 posizioni del portafoglio IWMO precedente (30/06/2026) fra quelle selezionate; 177 sarebbero rientrate anche nella selezione pura. 114 posizioni precedenti rappresentate nel Parent non vengono mantenute dal buffer. I conteggi sono per chiave titolo e non per righe grezze.

**Interpretazione:** è una buona evidenza a favore della combinazione buffer + partial turnover per spiegare i pesi osservati dell'ETF. Non è ancora una validazione definitiva della selezione MSCI: SWDA è un proxy del Parent, IWMO è a replica ottimizzata, il numero target 347 è provvisorio per la data settembre e i prezzi/tassi hanno copertura incompleta. Il modello non va presentato come replica esatta dell'indice o come previsione dei rendimenti futuri.

## 7.8 Confronto tra le due revisioni storiche ricostruite

| Indicatore — buffer + turnover 50% | 30/09/2026 | 30/11/2026 |
|---|---:|---:|
| Componenti target usati | 347* | 347 |
| Match con IWMO effettivo | 274 | 324 |
| Precisione | 78,96% | 93,37% |
| Recall | 78,51% | 92,05% |
| Peso IWMO catturato | 90,41% | 96,31% |
| Correlazione dei pesi | 0,9907 | 0,9858 |
| MAE | 0,0375 p.p. | 0,0326 p.p. |
| Top-10 in comune con IWMO | 9/10 | 9/10 |

*Per settembre, 347 è un proxy dal factsheet ufficiale MSCI del 30/10/2026; il numero esatto del 30/09 non è stato reperito. Per novembre, 347 è il dato ufficiale MSCI del 30/11/2026.

**Lettura complessiva:** in due revisioni distinte il modello buffer + turnover parziale spiega oltre il 90% del peso dell'ETF, con correlazione dei pesi vicina a 0,99 e MAE inferiore a 0,04 punti percentuali. La precisione e il peso catturato sono migliori a novembre, quando il conteggio ufficiale è disponibile e il matching ISIN è più completo. È un'evidenza replicata su due date a favore della struttura a più stadi, non una validazione statistica definitiva: restano proxy Parent, replica ottimizzata dell'ETF, copertura prezzi/tassi incompleta e l'ipotesi del cap emittente al 5%.

## 8. Decisione operativa

Nessuna modifica ai pesi IWMO o ai portafogli dell'utente. Il lavoro prosegue sulla ricostruzione storica review-by-review, usando le formule MSCI correnti e tenendo distinti:
- selezione dell'indice;
- pesi teorici dell'indice;
- pesi effettivi dell'ETF;
- variazioni di quantità e deriva dei prezzi.

L'obiettivo è ottenere una ricostruzione verificabile e non una sovrapposizione casuale con i titoli correnti.
