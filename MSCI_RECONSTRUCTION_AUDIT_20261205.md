# IWMO — ricostruzione empirica MSCI World Momentum
**Data:** 5 dicembre 2026  
**Data indice di riferimento:** 30 novembre 2026 (benchmark ufficiale consultato)  
**Fonte holdings IWMO:** snapshot BlackRock del 5 dicembre 2026  
**Data prezzi del modello Parent:** fino al 5 novembre 2026 (quindi proxy aggiornato al 5 dicembre, non una ricostruzione perfettamente point-in-time al 30 novembre)  
**Fonte proxy Parent:** SWDA, snapshot corrente  
**Stato:** modello indipendente; non replica ufficiale MSCI.

## 1. Correzione metodologica importante

La nota preliminare `MOMENTUM_WEIGHT_AUDIT_20261205.md` misurava la correlazione tra il momentum calcolato sui soli titoli IWMO correnti e i pesi del fondo. Il risultato (+0,133) non era una verifica adeguata della metodologia MSCI: il paniere era già selezionato e mancava il Parent Index. Non va interpretato come prova che il momentum abbia poca influenza sui pesi dell'indice.

La metodologia MSCI è cambiata nel luglio/agosto 2025: la revisione è trimestrale e introduce l'implementazione parziale del turnover. Il peso pro-forma deriva dal peso di capitalizzazione nel Parent Index moltiplicato per il Momentum Score; la documentazione di prodotto/filing consultata descrive un limite del 5% per emittente e un buffer del 50% sulla variazione di peso. Le regole di mantenimento riducono il turnover: non basta ordinare i titoli correnti e prendere meccanicamente i primi N.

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

## 3. Test indipendente già disponibile nel repository

Il file `holdings/parent_universe.json` contiene una ricostruzione SWDA-come-proxy, basata su 1.214 azioni del Parent investibile; prezzi/momentum disponibili per 1.130. Non è il file ufficiale MSCI e non va presentato come tale. Inoltre, il modello corrente usa prezzi con data momentum massima 5 novembre: il confronto con la fotografia MSCI al 30 novembre è indicativo e non perfettamente sincronizzato.

La variante con buffer di selezione e cap emittente al 5% produce:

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

## 4. Controllo dei primi dieci

Top 10 del modello con buffer e cap 5%: AAPL, LLY, MU, V, BRK B, JNJ, MA, XOM, ABBV, AMD.

Top 10 ufficiale MSCI World Momentum al 30 novembre 2026: MU, AMD, JNJ, GOOGL, XOM, ASML, GOOG, CSCO, INTC, RY.

Sovrapposizione: **4 su 10**. È il punto debole del modello: la distribuzione complessiva dei pesi sulle posizioni abbinate è ragionevole, ma il ranking dei maggiori pesi non replica perfettamente la fotografia ufficiale dell'indice. I titoli in comune sono MU, AMD, JNJ e XOM.

Per confronto, i primi dieci pesi del fondo IWMO al 5 dicembre sono MU, AMD, XOM, JNJ, AAPL, LLY, ASML, CSCO, PANW e MRK. Il modello ha 6 titoli in comune con questa lista. Non confondere questa sovrapposizione con la validazione del benchmark MSCI.

## 5. Cosa spiega i pesi

Il risultato sostiene una struttura a più stadi, non una semplice ponderazione per momentum:

1. Il Momentum Score influenza la selezione e il tilt.
2. La capitalizzazione flottante del Parent determina la base dimensionale.
3. Il limite per emittente impedisce concentrazioni eccessive.
4. I buffer di ranking e il turnover parziale mantengono parte delle posizioni e dei pesi precedenti.
5. La replica effettiva del fondo può differire dall'indice.

Esempi del modello con buffer/cap rispetto al fondo: AAPL 5,00% stimato contro 2,78% IWMO; MU 4,04% contro 5,23%; AMD 2,03% contro 4,11%; JNJ 3,09% contro 3,13%. Le differenze maggiori sono un invito a migliorare il Parent proxy e la ricostruzione del buffer, non a intervenire sui pesi reali.

## 6. Limiti e prossime verifiche

- SWDA è un proxy investibile, non il file completo dei componenti e dei pesi float-adjusted MSCI World.
- Il modello Parent corrente arriva al 5 novembre nei dati prezzo; non è sincronizzato esattamente con il benchmark MSCI al 30 novembre.
- Il modello `parent_universe.py` non sottrae i tassi risk-free locali e non implementa il 50% di turnover parziale.
- Il buffer usa i componenti IWMO correnti come proxy dei precedenti componenti dell'indice; non è il vero elenco ufficiale MSCI al review precedente.
- La copertura prezzi e il mapping Yahoo vanno verificati, soprattutto per share class e listing multipli.
- Il confronto pesi fondo/modello è cross-sectional e non è un backtest storico né una prova di causalità.
- La ricostruzione separata `review_nov2026.py` usa tassi locali e turnover parziale; il matching SWDA/IWMO per ticker/nome è stato corretto dopo aver rilevato che il CSV storico SWDA non valorizza gli ISIN. I risultati vanno considerati provvisori fino al completamento del nuovo workflow.

## 7. Decisione operativa

Nessuna modifica ai pesi IWMO o ai portafogli dell'utente. Il lavoro prosegue sulla ricostruzione storica review-by-review, usando le formule MSCI correnti e tenendo distinti:
- selezione dell'indice;
- pesi teorici dell'indice;
- pesi effettivi dell'ETF;
- variazioni di quantità e deriva dei prezzi.

L'obiettivo è ottenere una ricostruzione verificabile e non una sovrapposizione casuale con i titoli correnti.
