# IWMO Predictive Model — audit 6 dicembre 2026

## Obiettivo

Stimare **prima della revisione successiva** quali componenti IWMO saranno mantenuti, eliminati o introdotti. Il modello non deve ricostruire a posteriori le holdings e non deve usare variabili osservate alla data-obiettivo.

## Implementazione

- Script: `predict_iwmo_movements.py`
- Workflow: `.github/workflows/iwmo-predictive-model.yml`
- Output: `holdings/iwmo_predictive_model.json` e `holdings/iwmo_predictive_model.csv`
- Segnale corrente: 30 novembre 2026.
- Variabili: percentile di ranking, momentum z-score, momentum risk-adjusted 6/12 mesi, accelerazione 6-12 mesi, differenza momentum 6-12 mesi, peso nel Parent, volatilità, appartenenza e peso nella precedente IWMO.
- Modello: regressione logistica regolarizzata. Le holdings alla data-obiettivo sono usate solo per creare le etichette, mai come input.

## Validazione temporale disponibile

| Fase | Segnali | Holdings-obiettivo |
|---|---|---|
| Addestramento | 30/04/2026 | 30/06/2026 |
| Test temporale | 30/09/2026 | 30/11/2026 |

Il test di settembre-novembre copre 1.249 titoli nel Parent proxy; 331 dei 352 componenti azionari IWMO risultano abbinati all'universo, copertura 94,03%.

### Risultato del test fuori campione

| Metodo | Precisione/Recall top-N |
|---|---:|
| Regressione logistica | 60,73% |
| Solo ranking momentum | 64,95% |
| Buffer precedente + ranking | 65,26% |
| Sola permanenza | 45,62% |

AUC della regressione logistica: 0,8513; Brier score: 0,1380; log-loss: 0,44752.

**Conclusione:** il modello distingue in parte i titoli più probabili, ma nella selezione dei componenti non supera il semplice benchmark buffer + ranking. Il primo modello, quindi, **non è ancora un sistema predittivo validato** e non va usato per impartire segnali operativi. L'accuratezza in-sample (86,8% sul primo periodo) rispetto al 60,7% del test segnala rischio di overfitting.

## Secondo test: variazione dei pesi

È stato aggiunto un modello Ridge separato per stimare la variazione relativa del peso tra due snapshot, limitando il campione ai titoli presenti sia nello snapshot precedente sia in quello successivo.

Test temporale settembre-novembre 2026:
- Titoli continuativi abbinati: 230.
- MAE del modello sulla variazione logaritmica: 0,40242.
- MAE del benchmark di persistenza (variazione zero): 0,34484.
- RMSE modello: 0,51959; persistenza: 0,47727.
- Correlazione tra variazione effettiva e prevista: 0,1465.
- Accuratezza della direzione sui movimenti materiali: 44,95%.

**Conclusione:** anche il modello dei pesi è peggiore della persistenza. Le variazioni stimate nella dashboard sono diagnostiche e non vanno interpretate come previsioni affidabili o segnali di sovra/sottopeso.

## Correzioni di qualità dati

I titoli privi di momentum/rank non devono essere classificati automaticamente come uscite probabili. Lo script li separa come `DATA_GAP` / `UNRANKED`, distinguendoli dai veri `EXIT_RISK`. La riconciliazione tra snapshot usa ISIN e, quando assente, alias non ambigui ticker-borsa/nome.

## Stato delle previsioni al 30 novembre 2026

L'inferenza successiva usa correttamente lo snapshot ufficiale IWMO del 30 novembre come stato precedente, non quello di settembre. Nel Parent proxy sono abbinati 350 componenti IWMO. La prima classificazione sperimentale produce 317 permanenze, 13 rischi di uscita, 30 candidati di ingresso e 20 posizioni precedenti con dati momentum incompleti. Questi numeri sono ipotesi del modello, non decisioni ufficiali BlackRock.

## Cosa manca per raggiungere l'obiettivo

1. Aumentare il numero di coppie storiche indipendenti segnale-obiettivo, recuperando ulteriori snapshot ufficiali BlackRock e ricostruendo i segnali point-in-time.
2. Confrontare più famiglie di modelli e soglie solo con validazione walk-forward, senza selezionare parametri sul test finale.
3. Separare la previsione di entrate/uscite dalla previsione delle variazioni di peso; il primo modello di peso è stato testato ma respinto perché non batte la persistenza.
4. Per i pesi, testare la variazione futura rispetto al benchmark di persistenza, includendo il rendimento relativo del titolo, la variazione della capitalizzazione Parent e il turnover parziale.
5. Richiedere un vantaggio ripetibile rispetto a buffer + ranking e persistenza su più revisioni prima di promuovere il modello.

**Stato:** pipeline e primo modello implementati; capacità predittiva ancora insufficiente. Output e metriche aggiornati dal workflow GitHub Actions.
