# IWMO — Test prospettico del ranking prima del ribilanciamento
**Data analisi:** 6 dicembre 2026  
**Segnale:** ranking ricostruito al 30 settembre 2026  
**Esito:** holdings IWMO al 30 novembre 2026

## Domanda
I titoli che il nostro modello classifica più in alto a settembre ricevono davvero un aumento di peso in IWMO nella revisione successiva?

## Correzione metodologica MSCI
MSCI ha annunciato che dall'Index Review di agosto 2025 la frequenza dei Momentum Indexes passa da semestrale a trimestrale e introduce l'implementazione a turnover parziale. La metodologia pubblicata ad aprile 2025 descrive inoltre:
- performance a 6 e 12 mesi, escludendo l'ultimo mese;
- rendimento in valuta locale al netto del tasso privo di rischio locale;
- momentum corretto per volatilità, usando la volatilità settimanale annualizzata a 3 anni;
- standardizzazione in z-score, combinazione 50/50 e selezione per score positivo;
- peso proporzionale a capitalizzazione del Parent Index × Momentum Score;
- buffer per limitare il turnover e ribilanciamento condizionale in caso di shock di volatilità.

## Metodo del test
1. Si prende il ranking del modello archiviato in `review_sep2026.json`.
2. Si collegano i titoli allo snapshot IWMO successivo in `review_nov2026.json`, usando ISIN.
3. Per i titoli presenti in entrambi gli snapshot, si calcola la variazione del peso pubblicato: peso 30 novembre meno peso 30 settembre.
4. Si separano i titoli mantenuti, le nuove entrate e le uscite. Non si confonde il peso cambiato con un acquisto netto: il peso incorpora anche la variazione dei prezzi e altri effetti.

## Copertura
- Ranking con ISIN e stato confrontabile: 486.
- Titoli mantenuti in IWMO con peso confrontabile e rank valido: 220.
- Nuove entrate IWMO con rank settembre disponibile: 64.
- Uscite IWMO con rank settembre disponibile: 66.

## Risultato centrale
- Correlazione Pearson tra z-score di settembre e variazione del peso IWMO settembre-novembre (solo titoli mantenuti): **-0.26565**.
- Variazione media dei pesi del gruppo mantenuto: **0.03574 punti percentuali**.
- Mediana: **0.01731 punti percentuali**.
- Percentuale dei titoli mantenuti con peso in aumento: **77.7%**.

La correlazione negativa indica che, in questo singolo intervallo, i punteggi/ranghi più alti non hanno anticipato un aumento maggiore dei pesi. Anzi, tra i titoli con rank più elevato si osservano numerose riduzioni. Non è una prova che il momentum non funzioni: è un test della capacità del nostro ranking di prevedere le successive variazioni dei pesi dell'ETF, che è una domanda diversa.

## Esito per fasce di rank
| Rank settembre | Titoli mantenuti | Variazione media peso (pp) | Peso aumentato |
|---|---:|---:|---:|
| 1-25 | 23 | -0.07986 | 47.8% |
| 26-50 | 21 | 0.05745 | 85.7% |
| 51-100 | 37 | 0.00641 | 70.3% |
| 101-150 | 34 | 0.02686 | 70.6% |
| 151-200 | 25 | 0.06804 | 96% |
| 201-300 | 34 | 0.06259 | 91.2% |
| 301-400 | 29 | 0.07814 | 79.3% |
| 401-521 | 17 | 0.07334 | 82.4% |

## Stato delle nuove entrate
| Top rank settembre | Nuove entrate a novembre | Mantenuti | Uscite |
|---:|---:|---:|---:|
| 25 | 0 | 24 | 1 |
| 40 | 0 | 37 | 3 |
| 50 | 0 | 44 | 6 |
| 60 | 2 | 52 | 6 |
| 80 | 3 | 70 | 7 |
| 100 | 3 | 87 | 8 |
| 150 | 9 | 118 | 13 |
| 200 | 17 | 147 | 18 |
| 347 | 39 | 194 | 50 |
| 521 | 64 | 220 | 66 |

Tra le nuove entrate più alte nel ranking settembre figurano:
| Rank | Titolo | Peso IWMO novembre |
|---:|---|---:|
| 52 | 7272 — YAMAHA MOTOR | 0.0266% |
| 57 | TEAM — ATLASSIAN CORP CLASS A | 0.0667% |
| 70 | NTRA — NATERA | 0.1587% |
| 107 | SNOW — SNOWFLAKE | 0.2335% |
| 112 | DEMANT — DEMANT | 0.0157% |
| 114 | LOTB — LOTUS BAKERIES NV | 0.0193% |
| 134 | PUB — PUBLICIS GROUPE | 0.0428% |
| 151 | KRX — KINGSPAN GROUP PLC | 0.0280% |
| 155 | 9101 — NIPPON YUSEN | 0.0355% |
| 160 | ASRNL — ASR NEDERLAND | 0.0266% |
| 168 | EVO — EVOLUTION | 0.0146% |
| 169 | 9107 — KAWASAKI KISEN LTD | 0.0136% |
| 187 | MAERSK B — A P MOLLER MAERSK B | 0.0248% |
| 189 | MET — METLIFE | 0.1000% |
| 197 | WAT — WATERS CORP | 0.0970% |
| 200 | SY1 — SYMRISE AG | 0.0260% |
| 211 | MAERSK A — A P MOLLER MAERSK | 0.0175% |
| 221 | IHG — INTERCONTINENTAL HOTELS GROUP PLC | 0.0444% |
| 222 | 2801 — KIKKOMAN CORP | 0.0170% |
| 225 | VEEV — VEEVA SYSTEMS CLASS A | 0.0998% |

## Maggiori aumenti di peso osservati
| Titolo | Rank settembre | Peso settembre | Peso novembre | Variazione pp |
|---|---:|---:|---:|---:|
| XOM — EXXONMOBIL HOLDINGS CORP | 330 | 2.2741% | 3.2110% | +0.9370 |
| JNJ — JOHNSON & JOHNSON | 158 | 2.4098% | 3.2396% | +0.8299 |
| KO — COCA-COLA | 202 | 0.5573% | 1.3527% | +0.7954 |
| PANW — PALO ALTO NETWORKS | 11 | 0.8547% | 1.6359% | +0.7812 |
| ROP — ROCHE PS PAR AG | 479 | 0.7611% | 1.4883% | +0.7271 |
| CVX — CHEVRON | 362 | 1.0057% | 1.5996% | +0.5939 |
| CRWD — CROWDSTRIKE HOLDINGS CLASS A | 20 | 0.5371% | 1.0973% | +0.5602 |
| SHEL — SHELL | 351 | 0.8032% | 1.1562% | +0.3530 |
| NOVN — NOVARTIS AG | 375 | 0.8191% | 1.1398% | +0.3208 |
| COP — CONOCOPHILLIPS | 345 | 0.4262% | 0.7129% | +0.2868 |
| MPC — MARATHON PETROLEUM | 21 | 0.3448% | 0.6234% | +0.2787 |
| ALV — ALLIANZ | 92 | 0.2628% | 0.5330% | +0.2702 |
| UNP — UNION PACIFIC | 237 | 0.2774% | 0.5322% | +0.2549 |
| RY — ROYAL BANK OF CANADA | 42 | 1.3663% | 1.6093% | +0.2430 |
| PSX — PHILLIPS 66 | 44 | 0.3695% | 0.5877% | +0.2181 |

## Maggiori riduzioni di peso osservate
| Titolo | Rank settembre | Peso settembre | Peso novembre | Variazione pp |
|---|---:|---:|---:|---:|
| MRK — MERCK | 324 | 1.1046% | 0.0472% | -1.0573 |
| AMD — ADVANCED MICRO DEVICES | 18 | 4.6178% | 3.6241% | -0.9937 |
| MU — MICRON TECHNOLOGY | 1 | 5.5408% | 4.8030% | -0.7378 |
| STX — SEAGATE TECHNOLOGY HOLDINGS PLC | 2 | 1.5693% | 0.8984% | -0.6709 |
| ASML — ASML HOLDING | 78 | 2.6979% | 2.1786% | -0.5193 |
| WDC — WESTERN DIGITAL CORP | 6 | 1.2678% | 0.8033% | -0.4645 |
| MRVL — MARVELL TECHNOLOGY | 15 | 0.8959% | 0.5545% | -0.3414 |
| EQIX — EQUINIX REIT | 348 | 0.2878% | 0.0494% | -0.2385 |
| LITE — LUMENTUM HOLDINGS | 10 | 0.5309% | 0.3488% | -0.1822 |
| 8035 — TOKYO ELECTRON | 65 | 0.5825% | 0.4257% | -0.1568 |
| 6981 — MURATA MANUFACTURING | 17 | 0.4767% | 0.3226% | -0.1540 |
| 6752 — PANASONIC HOLDINGS | 12 | 0.4172% | 0.2812% | -0.1360 |
| 6857 — ADVANTEST | 63 | 0.6779% | 0.5478% | -0.1301 |
| 4062 — IBIDEN LTD | 3 | 0.2047% | 0.1001% | -0.1047 |
| TSEM — TOWER SEMICONDUCTOR | 28 | 0.1815% | 0.0931% | -0.0884 |

## Interpretazione e decisione sul modello
Il ranking di settembre **non supera ancora il test prospettico** come previsore delle variazioni di peso di IWMO. I titoli in cima erano spesso già presenti e diversi hanno perso peso nel periodo successivo. Alcune nuove entrate sono state anticipate, ma molte altre si trovano più in basso nella graduatoria.

Per ora non trasformerei il rank in una regola automatica di sovrappeso. Il prossimo passo corretto è ripetere il test su più trimestri, con lo stesso metodo, e confrontare:
- ranking puro;
- ranking con buffer;
- ranking con turnover parziale al 50%;
- modello semplice di persistenza (peso precedente invariato);
- benchmark casuale/decile per controllare che il risultato non sia dovuto alla distribuzione dei pesi.

## Verifica aggiuntiva: peso previsto contro persistenza

Ho aggiunto un confronto distinto dalla correlazione tra score e variazione di peso. Il join è conservativo e usa esclusivamente l'ISIN, collegando il ranking del 30 settembre al peso effettivo del 30 novembre.

### Copertura
- Universo comune con ISIN: **1.151 titoli**.
- Titoli con ranking settembre disponibile: **486**.
- Nel gruppo con ranking: **216 mantenuti**, **64 nuove entrate**, **70 uscite** e **136 non presenti in nessuno dei due snapshot**.
- Tra i primi 347 ranghi, **330** hanno un ISIN confrontabile; **222** risultano presenti a novembre.
- Precisione del gruppo top: **67,27%**; recall sulle partecipazioni novembre confrontabili: **67,48%**; peso IWMO novembre intercettato: **69,15%**.

### Previsione dei pesi contro persistenza

Per ogni titolo del campione comune confronto il peso IWMO effettivo di novembre con:
- **Persistenza:** peso osservato a settembre mantenuto invariato; zero per i titoli non presenti a settembre.
- **Parent × Momentum non cappato:** peso Parent SWDA proxy × Momentum Score, normalizzato sui primi 347 ranghi.
- **Parent × Momentum con cap 5%:** sensibilità del modello attualmente archiviato, che applica un limite del 5% per emittente. Il cap non è una regola MSCI World Momentum qui dimostrata.

| Campione | Metodo | MAE (pp) | RMSE (pp) | Correlazione |
|---|---|---:|---:|---:|
| Tutti i 1.151 ISIN comuni | Persistenza | 0,06112 | 0,24761 | 0,7117 |
| Tutti i 1.151 ISIN comuni | Parent × Momentum, senza cap | 0,06773 | 0,33811 | 0,6780 |
| Tutti i 1.151 ISIN comuni | Parent × Momentum, cap 5% | 0,06135 | 0,23534 | 0,7579 |
| 486 titoli con rank valido | Persistenza | 0,12150 | 0,36573 | 0,7063 |
| 486 titoli con rank valido | Parent × Momentum, senza cap | 0,14579 | 0,51444 | 0,6698 |
| 486 titoli con rank valido | Parent × Momentum, cap 5% | 0,13068 | 0,35364 | 0,7507 |
| 216 titoli mantenuti | Persistenza | 0,09527 | 0,20591 | 0,9426 |
| 216 titoli mantenuti | Parent × Momentum, senza cap | 0,13718 | 0,32412 | 0,8645 |
| 216 titoli mantenuti | Parent × Momentum, cap 5% | 0,12846 | 0,30037 | 0,8751 |

### Interpretazione

Il ranking settembre intercetta una parte significativa del portafoglio di novembre, ma **non dimostra ancora un vantaggio nella previsione dei pesi**. La persistenza ha MAE inferiore in tutti e tre i campioni. La variante con cap 5% migliora alcuni indicatori di correlazione/RMSE sull'intero universo, ma non il MAE e non il risultato sui titoli mantenuti. Poiché il cap è un'ipotesi non verificata, non lo considero una prova a favore della metodologia.

Il test non neutralizza il movimento dei prezzi, i cambi, le operazioni societarie o il campionamento ottimizzato dell'ETF. È quindi un diagnostico prospettico, non una misura degli acquisti/vendite effettivi dell'indice.

**Nota sul turnover parziale:** non uso la colonna `buffer_partial50_weight_pct` come previsione primaria di novembre: la ricostruzione di settembre usa il portafoglio IWMO del 30 giugno come proxy dei componenti precedenti, non uno snapshot ufficiale immediatamente precedente alla revisione di novembre.

### Decisione provvisoria

- Non usare il ranking per sovrappesare automaticamente i titoli già detenuti.
- Mantenere la persistenza come benchmark minimo da superare.
- Separare la previsione delle **entrate/uscite** dalla previsione dei **pesi**.
- Ripetere il test su altri trimestri e acquisire lo snapshot precedente corretto prima di valutare il turnover parziale.

## Limiti
- This is a one-interval forward diagnostic: signal snapshot 2026-09-30, next ETF holdings snapshot 2026-11-30.
- The September ranking is reconstructed from SWDA parent holdings and price/risk-free proxies, not official MSCI parent constituents or the official MSCI Momentum score file.
- The ETF holdings snapshots are not identical to the official MSCI index constituents; iShares may use representative sampling and operational holdings.
- Only 220 securities have both a valid September model rank and matched September-to-November weights while remaining in IWMO at both endpoints. New additions are analyzed separately.
- A constituent weight change is affected by price drift, index reweighting, corporate actions, currency and sampling. The calculation compares published portfolio weights, not pure active trades.
- September 2026 target constituent count used a provisional 347 from the nearest official October factsheet, not a confirmed September MSCI constituent count.
- One quarter is insufficient to establish a reliable predictive edge; the negative rank-to-weight-change correlation should be treated as an initial warning, not a stable law.

## Fonti metodologiche
- [Annuncio MSCI del 25 luglio 2025: trimestralità e turnover parziale](https://app2.msci.com/webapp/index_ann/DocGet?format=html&lang=en&pub_key=kiUSObVqj%2Fs%3D)
- [MSCI Momentum Indexes Methodology, aprile 2025](https://www.msci.com/indexes/documents/methodology/2_MSCI_Momentum_Indexes_Methodology_20250417.pdf)
- [MSCI World Momentum Index — composizione e factsheet](https://www.msci.com/indexes/index/703755/msci-world-momentum-index)
