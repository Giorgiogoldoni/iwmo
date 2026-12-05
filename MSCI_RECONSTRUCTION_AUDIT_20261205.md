# IWMO — ricostruzione empirica MSCI World Momentum
**Data:** 5 dicembre 2026  
**Data indice di riferimento:** 30 novembre 2026 (benchmark ufficiale consultato)  
**Fonte holdings IWMO:** snapshot BlackRock del 5 dicembre 2026  
**Data prezzi del modello Parent:** prezzi locali fino al 30 ottobre 2026 circa, coerenti con il mese di esclusione previsto dal calcolo al review del 30 novembre; snapshot holdings Parent SWDA al 30 novembre 2026  
**Fonte proxy Parent:** SWDA, snapshot corrente  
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

## 3. Ricostruzione storica della revisione di novembre: esecuzione completata

Il workflow GitHub Actions `IWMO November 2026 Review Reconstruction` è terminato con esito **success** il 5 dicembre 2026. La ricostruzione usa lo snapshot SWDA del 30 settembre 2026 come proxy storico del Parent, i prezzi fino al 5 novembre, tassi risk-free locali (con copertura parziale/proxy in alcuni mercati), e gli holdings IWMO del 30 settembre come proxy dei componenti/pesi precedenti. Il benchmark MSCI World Momentum pubblicato al 30 novembre 2026 ha 347 componenti.

| Metrica | Risultato |
|---|---:|
| Azioni Parent proxy | 1.211 |
| Prezzi/momentum validi | 1.128 |
| Copertura tassi risk-free | 95,73% del peso Parent coperto; 0,75% senza mapping |
| Componenti IWMO effettivi | 351 |
| Componenti precedenti IWMO | 349 |
| Componenti precedenti mantenuti nel buffer | 253 |
| Precedenti componenti fuori dal buffer | 96 |
| Componenti selezionati dal modello con buffer | 347 |
| Match con IWMO attuale | 327 (94,24% dei selezionati) |
| Peso IWMO attuale coperto dai match | 98,37% |

### Confronto delle tre varianti

| Variante | Correlazione pesi vs IWMO | MAE (punti %) | RMSE (punti %) | Top-10 in comune |
|---|---:|---:|---:|---:|
| Selezione pura per ranking | 0,904 | 0,105 | 0,267 | 7/10 |
| Ranking + buffer | 0,905 | 0,100 | 0,262 | 7/10 |
| Ranking + buffer + turnover parziale 50% | **0,977** | **0,038** | **0,124** | **9/10** |

La variante con turnover parziale migliora nettamente la corrispondenza dei pesi: correlazione +0,071 rispetto al solo buffer e MAE ridotto da 0,100 a 0,038 punti percentuali. È una prova empirica forte che il mantenimento dei pesi precedenti è essenziale per spiegare l'ETF, anche se il precedente portafoglio dell'ETF è solo un proxy dei pesi ufficiali dell'indice. I risultati qui riportati sono quelli del run completato con successo il 5 dicembre alle 20:00 UTC.

### Verifica separata contro la composizione ufficiale MSCI

La pagina ufficiale MSCI riporta al 30 novembre 2026 347 componenti e i seguenti primi dieci pesi: MU 4,29%; AMD 3,86%; JNJ 2,94%; Alphabet A 2,76%; XOM 2,69%; ASML 2,36%; Alphabet C 2,19%; CSCO 2,00%; INTC 1,82%; Royal Bank of Canada 1,56%. Il modello con turnover parziale condivide **7 titoli su 10** con questa lista (MU, AMD, JNJ, XOM, ASML, INTC, CSCO). È un controllo indipendente più pertinente del solo confronto con IWMO, ma non equivale a una verifica completa dei 347 pesi ufficiali.

Fonte: [MSCI World Momentum Index — composizione al 30 novembre 2026](https://www.msci.com/indexes/index/703755/msci-world-momentum-index).

### Principali titoli nel modello con turnover parziale

| Titolo | Peso modello | Peso IWMO 5/12 |
|---|---:|---:|
| MU | 5,00% | 5,23% |
| AMD | 4,37% | 4,11% |
| JNJ | 3,03% | 3,13% |
| AAPL | 2,87% | 2,78% |
| XOM | 2,87% | 3,17% |
| LLY | 2,73% | 2,77% |
| ASML | 2,29% | 2,22% |
| INTC | 2,17% | non presente |
| CSCO | 1,79% | 1,96% |
| PANW | 1,60% | 1,85% |

Top-10 overlap: **9 su 10** rispetto ai primi dieci pesi IWMO. Le stime principali si avvicinano sensibilmente ai pesi effettivi: AAPL 2,87% contro 2,78%; MU 5,00% contro 5,23%; AMD 4,37% contro 4,11%. Resta comunque una ricostruzione dell'ETF, non una replica ufficiale dei pesi MSCI.

## 6. Test indipendente già disponibile nel repository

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

Il modello storico con turnover parziale condivide **7/10** titoli con i primi dieci ufficiali MSCI al 30 novembre (MU, AMD, JNJ, XOM, ASML, INTC, CSCO) e **9/10** con i primi dieci pesi del fondo IWMO osservati il 5 dicembre. Il confronto con il fondo è più alto perché la ricostruzione usa gli holdings IWMO precedenti come proxy del buffer: non è una validazione indipendente del benchmark.

La lista ufficiale MSCI resta il controllo esterno più importante; per validare i pesi completi occorrono le constituent weights ufficiali e non soltanto i primi dieci.

## 7. Cosa spiega i pesi

Il risultato storico di novembre sostiene una struttura a più stadi, non una semplice ponderazione per momentum:

1. Il Momentum Score influenza la selezione e il tilt.
2. La capitalizzazione flottante del Parent determina la base dimensionale.
3. Il modello applica il cap del 5% per emittente descritto nel filing del prodotto; la ricostruzione del raggruppamento emittente resta approssimata perché usa nomi normalizzati.
4. I buffer di ranking e il turnover parziale mantengono parte delle posizioni e dei pesi precedenti.
5. La replica effettiva del fondo può differire dall'indice e può mostrare pesi ETF superiori al cap teorico dell'indice per effetto di campionamento e differenze di data/composizione.

Esempi del modello storico con turnover parziale rispetto al fondo: AAPL 2,87% stimato contro 2,78% IWMO; MU 5,00% contro 5,23%; AMD 4,37% contro 4,11%; JNJ 3,03% contro 3,13%. Le differenze maggiori sono un invito a migliorare il Parent proxy e la ricostruzione del buffer, non a intervenire sui pesi reali.

## 8. Limiti e prossime verifiche

- SWDA è un proxy investibile, non il file completo dei componenti e dei pesi float-adjusted MSCI World.
- Il calcolo momentum usa prezzi fino al mese precedente al review; il Parent è uno snapshot SWDA proxy e non i dati ufficiali float-adjusted MSCI.
- Il modello `parent_universe.py` non sottrae i tassi risk-free locali e non implementa il 50% di turnover parziale.
- Il buffer usa i componenti IWMO correnti come proxy dei precedenti componenti dell'indice; non è il vero elenco ufficiale MSCI al review precedente.
- La copertura prezzi è di 1.128 su 1.211 titoli; il mapping Yahoo va ancora verificato, soprattutto per share class e listing multipli. I tassi risk-free coprono il 95,73% del peso Parent; per Giappone, Svizzera e Australia sono usate serie proxy.
- Il confronto pesi fondo/modello è cross-sectional e non è un backtest storico né una prova di causalità.
- La ricostruzione `review_nov2026.py` è stata eseguita con successo; il matching ISIN/ticker/nome è stato corretto. Restano da verificare il mapping delle share class, il raggruppamento degli emittenti per il cap, i pesi flottanti Parent e il confronto con le constituent weights ufficiali MSCI.

## 9. Decisione operativa

Nessuna modifica ai pesi IWMO o ai portafogli dell'utente. Il lavoro prosegue sulla ricostruzione storica review-by-review, usando le formule MSCI correnti e tenendo distinti:
- selezione dell'indice;
- pesi teorici dell'indice;
- pesi effettivi dell'ETF;
- variazioni di quantità e deriva dei prezzi.

L'obiettivo è ottenere una ricostruzione verificabile e non una sovrapposizione casuale con i titoli correnti.
