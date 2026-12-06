# IWMO — audit aggiornato del portafoglio e della ricostruzione MSCI
**Data audit:** 6 dicembre 2026  
**Snapshot ufficiale IWMO:** 5 dicembre 2026, 19:12 UTC  
**Snapshot proxy Parent SWDA:** 5 dicembre 2026, 19:13 UTC  
**Stato:** analisi indipendente; nessuna modifica a holdings, pesi o portafogli.

## 1. Integrità dello snapshot ufficiale BlackRock

Il file `holdings/latest.json` riporta `source_status=official_blackrock` e l'endpoint API ufficiale iShares/BlackRock. Il controllo indipendente del file ha rilevato:

| Controllo | Risultato |
|---|---:|
| Righe/posizioni complessive | 384 |
| Azioni (Asset Class = Equity) | 351 |
| Posizioni non azionarie (cash, collateral e altre) | 33 |
| Somma dei pesi complessivi | 100,00003% |
| Azioni con momentum e rank disponibili | 346 |
| Azioni senza momentum sufficiente | 5 |
| Peso delle azioni con momentum | 97,90461% del fondo |
| Copertura del peso azionario | 98,329% |
| Data più recente dei prezzi usati | 5 novembre 2026 |

La precedente indicazione di 38 posizioni senza momentum va letta correttamente: 33 sono posizioni non azionarie, per le quali il ranking azionario non è applicabile; le sole azioni con storico insufficiente sono cinque.

### Cinque azioni ancora senza storico sufficiente

| Ticker | Società | Peso IWMO | Simbolo Yahoo | Stato |
|---|---|---:|---|---|
| SNDK | Sandisk | 0,74999% | SNDK | Storico parziale |
| 285A | Kioxia Holdings | 0,60918% | 285A.T | Storico parziale |
| GALD | Galderma Group | 0,16657% | GALD.SW | Storico parziale |
| ALAB | Astera Labs | 0,10324% | ALAB | Storico parziale |
| MICC | Magnum Ice Cream | 0,03445% | MICC.AS | Storico parziale |

Il peso complessivo di queste cinque posizioni è circa 1,6634% del fondo. Sono titoli con quotazione/storia recente o serie storica non sufficientemente lunga per il criterio attuale; non vanno classificati come titoli senza quotazione. La copertura del ranking è già elevata, ma il monitor deve continuare a ritentare il calcolo quando maturano nuove osservazioni.

## 2. Momentum sui soli titoli IWMO

Il ranking è calcolato sui 346 titoli azionari con dati sufficienti, non sull'intero MSCI World Parent. La correlazione tra Z-score proxy e peso effettivo è **+0,1325**: il momentum da solo spiega poco la dimensione delle posizioni.

| Quintile momentum (1 = più forte) | Titoli | Peso aggregato IWMO | Peso medio per titolo | Momentum medio 6m | Momentum medio 12m |
|---|---:|---:|---:|---:|---:|
| 1 | 69 | 32,158% | 0,4661% | 51,19% | 84,24% |
| 2 | 69 | 18,253% | 0,2645% | 27,68% | 46,94% |
| 3 | 69 | 16,419% | 0,2379% | 23,02% | 42,30% |
| 4 | 69 | 18,092% | 0,2622% | 18,82% | 41,01% |
| 5 | 70 | 12,984% | 0,1855% | 1,40% | 36,51% |

Il quintile con momentum più forte pesa molto più del quintile più debole, ma la relazione titolo per titolo resta debole. Questo è coerente con una ponderazione che dipende anche dalla capitalizzazione del Parent e dalle regole di costruzione.

### Esempi dal portafoglio ufficiale

| Titolo | Peso IWMO | Momentum 6m | Momentum 12m | Rank proxy |
|---|---:|---:|---:|---:|
| Micron (MU) | 5,23493% | 19,30% | 238,83% | 41 |
| AMD | 4,10820% | 15,99% | 88,25% | 258 |
| Exxon Mobil (XOM) | 3,17239% | 13,84% | 48,80% | 154 |
| Johnson & Johnson (JNJ) | 3,12544% | 23,02% | 48,35% | 42 |
| Apple (AAPL) | 2,78258% | 21,56% | 29,91% | 238 |
| Eli Lilly (LLY) | 2,76712% | 43,66% | 58,16% | 107 |
| ASML | 2,21700% | -5,80% | 40,97% | 328 |
| Cisco (CSCO) | 1,96232% | 13,06% | 39,17% | 250 |
| Palo Alto Networks (PANW) | 1,84949% | 89,48% | 58,76% | 51 |
| Merck (MRK) | 1,72132% | 32,41% | 82,28% | 28 |

Questi esempi escludono una regola semplicistica del tipo «più momentum = più peso». Un titolo può avere momentum molto forte ma un peso contenuto; un titolo con peso elevato può avere un rank proxy intermedio o basso.

## 3. Ricostruzione Parent SWDA — selezione e ponderazione

Il file `holdings/parent_universe.json` è stato generato il 5 dicembre 2026 alle 19:13 UTC usando l'API ufficiale iShares per SWDA. SWDA è un proxy investibile del Parent MSCI World, non il file ufficiale MSCI dei componenti e dei pesi float-adjusted.

| Indicatore | Risultato |
|---|---:|
| Azioni nell'universo SWDA proxy | 1.214 |
| Peso azionario SWDA proxy | 99,757% |
| Titoli con momentum disponibile | 1.130 |
| Numero target usato dal modello | 347 |
| Selezione pura abbinata a IWMO | 268 titoli |
| Peso IWMO intercettato dalla selezione pura | 83,13% |
| Selezione con buffer abbinata a IWMO | 316 titoli |
| Peso IWMO intercettato con buffer | 90,0038% |
| Peso modello attribuito ai 316 abbinamenti | 91,8624% |

### Confronto dei pesi: modello con buffer

Sui 316 titoli abbinati tra il Parent proxy e IWMO, il confronto tra peso stimato dal modello con buffer e peso effettivo dell'ETF dà:

- correlazione: **0,8837**;
- errore assoluto medio (MAE): **0,1051 punti percentuali**;
- RMSE: **0,2817 punti percentuali**.

Il risultato è significativo come verifica di coerenza: il modello ricostruisce una parte ampia della distribuzione dei pesi del fondo. Non è però una prova di replica dell'indice MSCI, perché il confronto è con l'ETF, che può utilizzare campionamento ottimizzato, e perché il Parent SWDA non coincide con i pesi ufficiali float-adjusted MSCI.

### Formula di lavoro meglio supportata dai dati

1. **Universo:** componenti del MSCI World Parent; nel nostro test, proxy SWDA.
2. **Segnale:** momentum locale a 6 e 12 mesi, escluso l'ultimo mese, corretto per volatilità settimanale su tre anni.
3. **Standardizzazione:** Z-score cross-sectional dei due segnali e combinazione 50/50; trasformazione dello score dopo winsorization.
4. **Selezione:** ranking con buffer, non semplice selezione meccanica dei migliori titoli correnti.
5. **Peso di base:** peso di capitalizzazione flottante del Parent moltiplicato per il Momentum Score.
6. **Implementazione:** le variazioni di peso e la replica ottimizzata possono produrre differenze tra indice e fondo.

Il modello di ponderazione usato nel test è `peso Parent proxy × Momentum Score`, normalizzato. Il codice mostra anche uno scenario con cap del 5% per emittente: **il cap resta un'ipotesi di scenario e non viene qui dichiarato regola accertata per MSCI World Momentum**.

La variante buffer usa le posizioni IWMO correnti come proxy dei componenti precedenti. È una proxy utile per la sensibilità, non la ricostruzione esatta del buffer MSCI. La ricostruzione storica della revisione di novembre, basata su snapshot ufficiali BlackRock del 30 settembre e 30 novembre, è documentata in `MSCI_RECONSTRUCTION_AUDIT_20261205.md`.

## 4. Decisioni metodologiche e limiti da preservare

- Fonte primaria delle holdings: esclusivamente BlackRock/iShares ufficiale.
- Gli snapshot Rebalix storici restano archivi legacy e non vengono usati come fonte ufficiale.
- Il momentum dei titoli IWMO è un proxy descrittivo, non il punteggio MSCI ufficiale.
- Il ranking sui soli titoli detenuti è survivorship-biased e non misura la selezione sull'intero Parent.
- SWDA è un proxy investibile, non il dataset ufficiale MSCI.
- Mancano tassi risk-free locali completi e storici, membership Parent storica completa e pesi ufficiali MSCI precedenti alle revisioni.
- Non attribuire a BlackRock una regola dedotta da correlazioni o da un singolo snapshot.
- Non modificare i pesi pubblicati, le holdings o le strategie dell'ETF sulla base di questa analisi.

## 5. Conclusione

L'evidenza più convincente è che la selezione non è un semplice Top 347 basato sul momentum e che i pesi non sono proporzionali al solo score. La struttura **capitalizzazione Parent × Momentum Score**, combinata con buffer e implementazione graduale, spiega molto meglio la distribuzione osservata rispetto alla correlazione tra momentum e peso dei soli titoli già detenuti.

Il risultato con buffer (316 abbinamenti, 90,00% del peso IWMO catturato, correlazione 0,8837) è il modello proxy di riferimento per proseguire la ricerca. Deve restare separato dal portafoglio ufficiale e accompagnato dai limiti sopra elencati.
