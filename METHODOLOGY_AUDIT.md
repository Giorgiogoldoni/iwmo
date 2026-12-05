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

Il repository [Giorgiogoldoni/azionario](https://giorgiogoldoni.github.io/azionario/) è utilizzato come universo aggiuntivo di ricerca, non come sostituto dell'universo Parent MSCI World.

- Il processo legge soltanto le sezioni azionarie EU, IT e US; esclude ETF, leva, ETP e liste tematiche.
- I ticker vengono confrontati con le partecipazioni IWMO ufficiali usando ticker esatto, nome normalizzato e, in modo conservativo, ticker-base più similarità del nome.
- Per i titoli non abbinati vengono calcolati rendimenti a 6 e 12 mesi con esclusione approssimata dell'ultimo mese e volatilità stimata su circa un anno di prezzi giornalieri campionati settimanalmente.
- Il ranking principale normalizza separatamente il gruppo Europa+USA; la watchlist italiana estesa ha una graduatoria autonoma, per non mescolare universi di ampiezza e liquidità molto diversi. In entrambi i gruppi si usano Z-score cross-sectional dei due rendimenti aggiustati per volatilità, combinati 50/50 e trasformati in un punteggio leggibile.
- Output: `holdings/azionario_candidates.json`, `holdings/azionario_candidates.csv` e pagina `candidates.html`.

Questo radar è intenzionalmente chiamato **Momentum proxy AZIONARIO**. Non è un Momentum Score MSCI: non dispone di membership storica Parent MSCI World, risk-free locale, volatilità settimanale a 3 anni, pesi Parent, buffer o regole complete di turnover. I titoli non presenti in IWMO non vanno interpretati come esclusioni MSCI. La copertura e la data di ogni storico sono esposte nel file di output.


## Integrazione AZIONARIO — primo audit del 5 dicembre 2026

È stato aggiunto un motore separato che legge direttamente:
- `azionario.json` dal repository `Giorgiogoldoni/azionario`;
- gli storici giornalieri `data/charts/*.json` dello stesso repository;
- `holdings/latest.json` per il confronto con le partecipazioni IWMO.

Risultato della prima elaborazione:
- 1.242 azioni nell'universo AZIONARIO EU + IT + US (le sezioni ETF, leva, temi e scanner sono escluse);
- 384 righe nell'istantanea IWMO utilizzata dal confronto;
- 176 corrispondenze individuate con matching conservativo di ticker/nome;
- 1.190 storici utilizzabili su 1.242; 47 non disponibili o insufficienti;
- 1.017 titoli non riconosciuti tra le partecipazioni IWMO e con storico calcolabile, inseriti nel radar esplorativo.

### Calcolo del radar indipendente

- Rendimenti 6 e 12 mesi con esclusione approssimativa dell'ultimo mese (offset di 22 sedute).
- Volatilità stimata su circa un anno, campionando le chiusure giornaliere ogni cinque sedute e annualizzando.
- Rendimenti corretti per la volatilità.
- Z-score cross-sectional separati, combinazione 50/50, nuova standardizzazione, clipping a +/-3 e trasformazione in score.
- I candidati sono ordinati per score proxy; sono mantenuti anche il segnale e lo score già pubblicati da AZIONARIO.

Questa graduatoria NON è una replica MSCI: gli storici AZIONARIO disponibili sono circa 1,5 anni, non i 3 anni settimanali richiesti dalla metodologia MSCI; non sono applicati tassi risk-free locali, pesi del Parent Index, regole MSCI di eleggibilità, buffer, limiti per emittente o appartenenza storica. L'universo EU/IT/US non copre il mondo e comprende anche titoli italiani di dimensione inferiore all'universo MSCI World. La presenza in cima al radar segnala forza relativa nel campione AZIONARIO, non una probabile inclusione certa in IWMO.

La pagina pubblica è `candidates.html`; il file dati completo è `holdings/azionario_candidates.json` e la graduatoria esportabile è `holdings/azionario_candidates.csv`. Il workflow `IWMO AZIONARIO Candidate Radar` aggiorna il radar nei giorni feriali e può essere lanciato manualmente.
