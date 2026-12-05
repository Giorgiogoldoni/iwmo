> **Aggiornamento metodologico (5 dicembre 2026):** questa è una prima analisi esplorativa, non la ricostruzione completa MSCI. La correlazione +0,133 riportata sotto confronta il proxy momentum dei soli titoli IWMO correnti con i pesi del fondo e non misura l'effetto del momentum sui pesi dell'indice Parent. Per la ricostruzione che usa universo SWDA, cap emittente e buffer, consultare [MSCI_RECONSTRUCTION_AUDIT_20261205.md](MSCI_RECONSTRUCTION_AUDIT_20261205.md). L'analisi successiva trova una correlazione di 0,884 tra pesi stimati e pesi IWMO sui 316 titoli abbinati, con limiti esplicitati nel nuovo audit.

# IWMO — audit empirico del momentum e dei pesi
**Data analisi:** 5 dicembre 2026  
**Snapshot holdings:** 5 dicembre 2026, 19:12 UTC  
**Ultime osservazioni di prezzo usate dal calcolo:** 3–5 novembre 2026  
**Perimetro:** sole azioni presenti nello snapshot IWMO; non è una ricostruzione dell'universo MSCI World.

## 1. Copertura del calcolo

- Componenti azionari nello snapshot: **351**.
- Titoli con proxy momentum completo e ranking: **346 (98,6%)**.
- Copertura del peso dell'ETF per i titoli calcolabili: **97,90%**.
- Titoli senza storico sufficiente: SNDK, 285A, GALD, ALAB, MICC (peso complessivo circa 1,66%).
- Il ranking è interno ai 346 titoli IWMO osservabili: non indica la posizione del titolo rispetto a tutti i componenti del MSCI World Parent.

## 2. Metodo effettivamente implementato

Il monitor usa prezzi rettificati Yahoo Finance, rendimenti locali a 6 e 12 mesi con esclusione approssimativa dell'ultimo mese e volatilità annualizzata dei rendimenti settimanali su un massimo di tre anni. I rendimenti vengono divisi per la volatilità; i due segnali sono standardizzati all'interno dei soli titoli IWMO disponibili e combinati al 50/50. Il valore Z è limitato a +/-3 e trasformato in un punteggio proxy.

**Non è il punteggio MSCI ufficiale.** Non viene sottratto il tasso privo di rischio locale; manca la standardizzazione sull'universo Parent completo; la copertura e la storia dei prezzi possono introdurre bias. I valori non vanno quindi usati per attribuire a BlackRock una regola di selezione ufficiale.

## 3. Risultato: momentum e peso sono solo debolmente associati

Sui 346 titoli con dati:

- Correlazione tra Z-score proxy e peso IWMO: **+0,133**.
- Correlazione tra posizione in classifica (1 = momentum più alto) e peso: **-0,133**.

La relazione è positiva nel segno atteso, ma debole: il momentum da solo non spiega la dimensione delle posizioni. Il peso dipende anche dalla capitalizzazione nel Parent Index, dai vincoli e buffer dell'indice, dalla liquidità e dalla replica ottimizzata del fondo.

### Quintili per ranking momentum

| Quintile (1 = momentum più alto) | Titoli | Peso medio per titolo | Peso aggregato | Momentum medio 6m | Momentum medio 12m |
|---|---:|---:|---:|---:|---:|
| 1 | 69 | 0,466% | 32,16% | 51,19% | 84,24% |
| 2 | 69 | 0,265% | 18,25% | 27,68% | 46,94% |
| 3 | 69 | 0,238% | 16,42% | 23,02% | 42,30% |
| 4 | 69 | 0,262% | 18,09% | 18,82% | 41,01% |
| 5 (momentum più basso) | 70 | 0,185% | 12,98% | 1,40% | 36,51% |

Il quintile superiore ha un peso aggregato molto maggiore del quintile inferiore. Tuttavia, la dispersione all'interno dei quintili e i casi dei maggiori pesi mostrano che non si può dedurre il peso dal solo momentum.

## 4. Esempi che falsificano una regola «più momentum = più peso»

| Titolo | Peso IWMO | Rank momentum proxy |
|---|---:|---:|
| MU — Micron | 5,235% | 41 |
| AMD — Advanced Micro Devices | 4,108% | 258 |
| ASML | 2,217% | 328 |
| AMAT — Applied Materials | 1,245% | 329 |
| MRNA — Moderna | 0,321% | 2 |
| SN — SharkNinja | 0,104% | 3 |

Sono esempi di una distinzione essenziale: il momentum può contribuire alla scelta del titolo, ma non determina direttamente il suo peso finale. In particolare, un titolo con momentum molto elevato può restare una posizione piccola; un titolo con peso elevato può avere un ranking momentum mediocre.

## 5. Estremi del ranking proxy

**Primi 10:** 6098 Recruit Holdings, MRNA, SN, RPRX, O39 DBS Group, GMAB, DB1 Deutsche Börse, DSFIR DSM-Firmenich, OKTA, VLO.

**Ultimi 10:** FPH, 7735 Screen Holdings, NET, HEXA B, CCH, AKRBP, LYB, 5713 Sumitomo Metal Mining, WDS, FANG.

Queste graduatorie sono diagnostiche e relative al solo paniere IWMO corrente, non segnali di acquisto/vendita.

## 6. Conclusioni operative per la ricerca

1. **Confermato:** i dati di prezzo consentono un monitoraggio momentum indipendente per quasi tutto il peso dell'ETF.
2. **Confermato:** nel paniere corrente il quintile con momentum più alto presenta mediamente pesi maggiori.
3. **Non dimostrato:** che BlackRock assegni il peso in proporzione al momentum score. La correlazione osservata è troppo debole e il Parent Index non è nel campione.
4. **Non dimostrato:** che i titoli con ranking basso siano candidati all'uscita. Occorrono confronti tra revisioni e il buffer MSCI.
5. **Passo successivo:** misurare, per ogni revisione trimestrale, ingresso/uscita e variazione di peso rispetto a momentum, capitalizzazione flottante e peso Parent. Separare sempre effetto prezzo, variazione quantità e ribilanciamento.

## 7. Vincolo di integrità

Questo audit non modifica holdings, pesi, universo o portafogli. Non trasforma il proxy in una replica dell'indice ufficiale e non presenta le ipotesi come regole BlackRock. La pagina interattiva [Momentum titoli](momentum.html) mostra il ranking aggiornato dal monitor; il dettaglio metodologico è in [Metodologia](methodology.html).
