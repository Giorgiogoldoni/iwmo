# IWMO — matrice completa Parent / Momentum / pesi
**Data di riferimento:** 30 novembre 2026  
**Generata:** 6 dicembre 2026  
**Fonte Parent:** snapshot storico iShares SWDA, proxy investibile MSCI World  
**Fonte IWMO:** snapshot storico ufficiale BlackRock al 30/11/2026  
**Prezzi:** momentum con data di osservazione fino al 29/10/2026 circa, escluso l'ultimo mese.

## Perimetro e copertura
- Righe azionarie Parent: 1211
- Titoli con momentum calcolabile: 1132 (su 1211)
- Partecipazioni azionarie IWMO: 352
- Selezione modello con buffer: 347
- Match modello/IWMO: 321
- Match selezionati con peso effettivo disponibile: 321
- Titoli IWMO precedenti inclusi nel Parent: 342
- Titoli senza score momentum: 79

## Risultato del modello con buffer + turnover parziale 50%
| Metrica | Risultato |
|---|---:|
| Precisione | 92.51% |
| Recall | 91.19% |
| Peso IWMO catturato | 96.40% |
| Correlazione pesi modello / IWMO | 0.9859 |
| MAE | 0.0326 p.p. |
| RMSE | 0.0947 p.p. |
| Sovrapposizione top 10 | 9/10 |

## Interpretazione
La matrice CSV allegata contiene per ogni titolo Parent: identificativi, peso SWDA proxy, rendimenti 6/12 mesi, volatilità, rendimenti in eccesso dal risk-free locale, score e rank ricostruiti, pesi pro-forma, peso stimato con buffer/turnover, peso IWMO effettivo e peso IWMO precedente.

Il dato più utile è la correlazione 0.9859 e l'errore medio assoluto 0.0326 p.p. sui titoli abbinati. È una buona capacità di ricostruzione dei pesi del fondo, ma non prova che l'algoritmo proprietario sia identico: SWDA è un proxy del Parent e IWMO è un fondo a replica ottimizzata.

Il test con turnover parziale è particolarmente sensibile all'uso dei pesi IWMO precedenti come proxy della permanenza nell'indice. Questo passaggio rende il confronto più vicino ai pesi del fondo ma riduce l'indipendenza della validazione. Non va quindi letto come una previsione out-of-sample.

## Principali differenze assolute tra peso modello e peso IWMO
| Ticker | Rank | Peso modello % | Peso IWMO % | Scarto p.p. |
|---|---:|---:|---:|---:|
| ROP | 368 | 0.5035 | 1.4883 | -0.9848 |
| AMD | 75 | 4.3715 | 3.6241 | 0.7474 |
| MRK | 137 | 0.6779 | 0.0472 | 0.6306 |
| AMAT | 264 | 1.5653 | 1.2138 | 0.3515 |
| XOM | 89 | 2.8679 | 3.2110 | -0.3431 |
| STX | 54 | 1.2312 | 0.8984 | 0.3328 |
| MRVL | 109 | 0.7897 | 0.5545 | 0.2353 |
| JNJ | 69 | 3.0271 | 3.2396 | -0.2126 |
| WDC | 100 | 1.0046 | 0.8033 | 0.2013 |
| MU | 7 | 5.0000 | 4.8030 | 0.1970 |
| ROP | 63 | 1.2925 | 1.4883 | -0.1958 |
| MRK | 55 | 1.5565 | 1.7337 | -0.1772 |
| KO | 90 | 1.1842 | 1.3527 | -0.1685 |
| CVX | 107 | 1.4445 | 1.5996 | -0.1550 |
| DELL | 12 | 0.7092 | 0.5584 | 0.1507 |

## Titoli IWMO non selezionati dal modello buffer
Il numero di partecipazioni correnti IWMO che non rientrano nella selezione buffer, nell'universo Parent abbinato, è 43. Sono casi prioritari per controllare differenze di replica, corporate actions, identificativi e data di review; non vanno automaticamente classificati come errori del fondo.

## Limiti da mantenere espliciti
1. SWDA è un proxy investibile, non il file completo dei componenti e dei pesi float-adjusted MSCI World.
2. Il modello applica una ricostruzione del buffer e del turnover, non una riproduzione certificata dell'algoritmo MSCI.
3. Il 50% di turnover parziale usa i precedenti holdings IWMO come proxy e quindi non costituisce un test totalmente indipendente.
4. Le differenze di peso tra ETF e indice possono dipendere dalla replica ottimizzata, dal cash, dai derivati e dalle date dei dati.
5. Il limite del 5% per emittente resta un'ipotesi di scenario, non una regola dimostrata per IWMO.

## File collegato
La matrice riga per riga è disponibile in `holdings/iwmo_parent_momentum_weight_matrix_20261130.csv`.
