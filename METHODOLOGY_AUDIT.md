# IWMO — metodologia di ricostruzione e audit

Aggiornato: 5 dicembre 2026

## Stato dei dati

- Fondo: iShares Edge MSCI World Momentum Factor UCITS ETF (IWMO), ISIN IE00BP3QZ825.
- Benchmark dichiarato da BlackRock: MSCI World Momentum Index (Net).
- BlackRock dichiara ribilanciamento trimestrale e metodologia di replica ottimizzata.
- Ultima fotografia ufficiale verificata nella scheda iShares consultata: 3 dicembre 2026, 351 partecipazioni.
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
