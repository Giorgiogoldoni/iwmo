# IWMO — matrice Parent / Momentum / capitalizzazione e pesi

**Data di riferimento:** 30 novembre 2026  
**Ricalcolo matching:** 6 dicembre 2026, dopo correzione collisioni ticker tra mercati  
**Fonte Parent:** snapshot storico iShares SWDA, proxy investibile MSCI World  
**Fonte IWMO:** snapshot storico ufficiale BlackRock al 30/11/2026  
**Prezzi:** rendimenti locali 6/12 mesi, escluso l'ultimo mese; ultimo prezzo circa 29-30/10/2026.

## 1. Perimetro e copertura

- Righe azionarie Parent: 1.211
- Titoli con momentum calcolabile: 1.132
- Partecipazioni azionarie IWMO: 352
- Target indice MSCI World Momentum: 347 componenti
- Selezione pura per rank: 347; match con IWMO: 291
- Selezione con buffer: 347; match con IWMO: 319
- Peso IWMO catturato dalla selezione con buffer: 94,71%
- Copertura prezzi: 96,86% del peso Parent; risk-free mancante: 1,07% del peso Parent

## 2. La capitalizzazione conta: confronto dei modelli di ponderazione

Il test mantiene **identica la selezione pura di 347 titoli** e cambia solo la formula di peso. Il confronto usa i 291 titoli selezionati con peso IWMO abbinato. La capitalizzazione Parent deriva dai market value SWDA, quindi è una proxy della capitalizzazione corretta per flottante MSCI.

| Modello di peso | Correlazione con peso IWMO | MAE (p.p.) | RMSE (p.p.) |
|---|---:|---:|---:|
| A. Capitalizzazione Parent pura + cap emittente 5% | 0,8980 | 0,1048 | 0,2584 |
| B. Capitalizzazione Parent × Momentum Score + cap emittente 5% | 0,9366 | 0,0884 | 0,2214 |

Il modello B migliora la correlazione da 0,8980 a 0,9366 e riduce MAE/RMSE rispetto alla capitalizzazione pura. Questo è coerente con la struttura MSCI: il peso di partenza è legato alla capitalizzazione del Parent e viene modificato dal Momentum Score; il limite per emittente agisce successivamente.

**Attenzione:** il cap al 5% è una regola di lavoro da verificare rispetto alla metodologia applicabile e al raggruppamento degli emittenti; non va trattato come prova definitiva di ogni dettaglio operativo. Inoltre il confronto usa la selezione ricostruita e non un elenco ufficiale MSCI completo.

## 3. Selezione e buffer

| Metrica | Selezione pura | Rank buffer |
|---|---:|---:|
| Titoli selezionati | 347 | 347 |
| Match IWMO | 291 | 319 |
| Precisione | 83,86% | 91,93% |
| Recall | 82,67% | 90,63% |
| Peso IWMO catturato | 90,41% | 94,71% |
| Correlazione pesi prima del turnover | 0,9366 | 0,9378 |
| MAE (p.p.) | 0,0884 | 0,0849 |
| RMSE (p.p.) | 0,2214 | 0,2157 |

Il modello buffer + turnover parziale 50% riporta correlazione 0,9927, MAE 0,0267 p.p., RMSE 0,0695 p.p. e top-10 overlap 9/10. È un confronto descrittivo, **non una validazione indipendente**: usa i precedenti pesi IWMO come proxy di permanenza e aggiustamento del turnover. Il buffer ricostruito usa il precedente portafoglio ETF, non i precedenti componenti ufficiali dell'indice.

## 4. Controllo delle collisioni cross-market

Il matching è stato corretto: non viene più utilizzato un alias generico basato sul solo ticker. I casi verificati ora sono distinti:

| Ticker | ISIN | Emittente / linea | Peso IWMO |
|---|---|---|---:|
| ROP | CH1499059983 | Roche PS (Svizzera) | 1,4883% |
| ROP | US7766961061 | Roper Technologies (USA) | non abbinato |
| MRK | US58933Y1055 | Merck & Co (USA) | 1,7337% |
| MRK | DE0006599905 | Merck (Germania) | 0,0472% |

Questo elimina la precedente attribuzione errata del peso Roche a Roper e riduce le distorsioni nelle metriche. La matrice CSV è stata rigenerata direttamente dal CSV di review appena ricalcolato, mantenendo identificativi e pesi per ISIN.

## 5. Lettura dei risultati

La capitalizzazione pura spiega già una parte importante della struttura dei pesi, ma il momentum migliora la corrispondenza con IWMO nel campione. Il risultato non autorizza ancora a usare il modello come previsore: una parte della corrispondenza dipende dalla selezione proxy e dal cap ipotizzato. Il turnover 50% migliora molto la somiglianza perché incorpora il portafoglio precedente, ma non è una prova indipendente della formula.

## 6. Limiti e prossimi test

1. SWDA è un proxy investibile del Parent MSCI World, non il file ufficiale completo dei componenti e dei pesi float-adjusted.
2. Il Momentum Score è una ricostruzione quantitativa, non il valore ufficiale MSCI.
3. Il precedente IWMO è un proxy per buffer e turnover, non la composizione ufficiale precedente dell'indice.
4. La replica ottimizzata dell'ETF può differire dall'indice per campionamento, liquidità, corporate actions e gestione operativa.
5. Il cap e il raggruppamento per emittente richiedono un controllo metodologico più approfondito.
6. Il test decisivo è out-of-sample su più revisioni storiche: stimare selezione e pesi usando solo informazioni disponibili alla data, quindi confrontarli con il successivo snapshot IWMO senza usare holdings futuri.

**Conclusione provvisoria:** la capitalizzazione non è un dettaglio accessorio. Nel campione la ponderazione capitalizzazione × momentum con cap emittente riproduce meglio i pesi osservati rispetto alla capitalizzazione pura. Il vantaggio va verificato su più date prima di considerare il modello utilizzabile per anticipare le modifiche future.
