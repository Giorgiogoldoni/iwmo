# IWMO — diagnosi copertura prezzi e mapping listing
**Data:** 5 dicembre 2026  
**Ambito:** audit tecnico del modello storico al 30 novembre 2026. Nessuna modifica a holdings, pesi o portafogli.

## Stato del workflow
Il run GitHub Actions `IWMO November 2026 Review Reconstruction` #23 (run ID `47566001332`, commit `8c240798787b19772e49155655cd7d70c63de7f5`) è stato osservato in stato `in_progress`: acquisizione snapshot IWMO ufficiale completata; ricostruzione prezzi/momentum ancora in esecuzione. Non dichiarare questo run concluso finché GitHub non riporta una conclusion.

Il file `holdings/review_nov2026.json` presente nel branch durante il controllo è generato alle 20:28 UTC, prima dell'avvio del run #23 alle 20:32 UTC. I suoi risultati sono quindi una baseline già disponibile, non l'esito certificato del run #23.

## Baseline prezzi — snapshot SWDA 30/11/2026
- Universo Parent proxy SWDA: 1.211 azioni.
- Momentum valido: 1.126 (92,98% dei titoli; 96,74% del peso).
- Mancanti: 85 titoli, pari al 3,26495% del peso Parent.
- Copertura tassi risk-free: 95,987% del peso; 0,748% senza mapping.
- I mancanti non sono concentrati solo in Asia: 31 righe con location USA pesano 2,203% del Parent, Hong Kong 14 righe/0,214%, Giappone 2/0,087%; il resto è distribuito su Europa, Canada, Israele e altri mercati.

## Difetto individuato nel mapping Yahoo
`monitor_holdings.py::yahoo_ticker(ticker, isin)` sceglie in via predefinita il suffisso Yahoo dal prefisso paese dell'ISIN. Questo è inadeguato quando il paese di domicilio dell'emittente differisce dalla borsa della linea detenuta nel Parent.

Esempi presenti tra i titoli senza momentum:
- Linde (LIN), ISIN IE…, exchange NASDAQ, risolto come `LIN.IR` invece di `LIN`.
- Accenture (ACN), Eaton (ETN), Medtronic (MDT), Trane (TT), Aon (AON), CRH e WTW: linee USA con ISIN IE…, risolte con suffisso `.IR`.
- Airbus (AIR), ISIN NL…, exchange Euronext Paris, risolto come `AIR.AS` invece della linea di Parigi `AIR.PA`.
- Ferrari (RACE), ISIN NL…, Borsa Italiana, risolto come `RACE.AS` invece di `RACE.MI`.
- Hong Kong: alcuni codici richiedono zero-padding o mapping puntuale; es. `388.HK` va verificato rispetto al formato Yahoo corretto.
- Canada: i simboli .TO richiedono verifica per le classi e i ticker con suffissi (es. GIB.A, RCI.B).

## Evidenza Asia separata già presente
`holdings/asia_quotes.json` (generato 5 dicembre 2026 11:06 UTC) riporta:
- Giappone: 501/501 quotazioni disponibili, 494 con almeno 3 anni.
- Australia: 196/198, 187 con almeno 3 anni.
- Hong Kong: 87/88, 86 con almeno 3 anni.
- Cina A-shares: 299/300, 297 con almeno 3 anni.
- Nasdaq 100: 101/101, 95 con almeno 3 anni.
Sono universi/proxy di copertura, non membership storica MSCI World e non vanno inseriti automaticamente nel Parent storico. Le quotazioni Asia indicano che l'assenza di prezzi nel modello non può essere attribuita genericamente alla mancanza di mercati asiatici: occorre correggere la risoluzione puntuale dei simboli e verificare la storia al cutoff.

## Intervento tecnico successivo
1. Introdurre un resolver di simboli Yahoo consapevole della borsa effettiva (`Exchange`) e non solo del paese dell'ISIN.
2. Priorità: listing USA (ticker plain su NASDAQ/NYSE), quindi mapping espliciti per Euronext Paris, Milano, Bruxelles, Amsterdam, Toronto e Hong Kong; conservare ISIN override per casi speciali.
3. Per ogni simbolo candidato, validare che la serie abbia almeno 274 sedute prima del cutoff 30/11/2026 e che l'ultima osservazione usata sia coerente con il mese di esclusione. Non sostituire prezzi mancanti con quotazioni di un'altra listing senza verifica di share class/ISIN.
4. Rigenerare la review di novembre e confrontare precisione, recall, peso catturato, correlazione, MAE/RMSE e top-10 prima/dopo il mapping.
5. Separare sempre gli errori di mapping, le serie troppo corte e i titoli realmente non quotabili.

## Vincoli di interpretazione
- SWDA resta un proxy investibile del Parent MSCI, non l'universo ufficiale MSCI completo.
- Il ranking AZIONARIO EU/IT/US e il basket Asia non sono sostituti dell'universo Parent.
- Non usare Rebalix come fonte ufficiale e non modificare il portafoglio IWMO sulla base di questa diagnosi.
- Il cap emittente 5% resta uno scenario da verificare, non una regola MSCI World Momentum qui dimostrata.


## Stato esecuzione intervento — 5 dicembre 2026, 20:36 UTC
- Implementato in `review_nov2026.py` un resolver exchange-aware: usa la borsa della linea detenuta per scegliere il simbolo Yahoo, conserva gli override ISIN espliciti e usa il resolver legacy solo come fallback.
- Correzioni coperte: listing USA senza suffisso per emittenti con ISIN IE; suffissi distinti per Tokyo, Hong Kong (zero-padding numerico), Australia, Londra, Parigi, Milano, Bruxelles, Amsterdam, Svizzera, Toronto, Singapore e altri mercati.
- Commit: `f219b99daddc01adbb02e7782feef8632eb90cb7`.
- Verifica file: blob `0b25f32b5deb9c3bc72cbde84ab8a8f8a40949d9`.
- Workflow di verifica automatica #24, run ID `47566332771`: avviato automaticamente dal push; al momento dell'aggiornamento è in esecuzione. Non sono ancora disponibili metriche post-fix.
- Nessun holdings o peso del portafoglio è stato modificato. La valutazione del fix dipenderà dal confronto tra copertura e metriche pre/post.


## Secondo controllo: regressione del resolver e correzione
Il run #24 (`47566332771`) è terminato con successo tecnico ma ha ridotto la copertura da 1.126 a 1.080 titoli validi. L'ispezione puntuale dei simboli mancanti ha identificato due difetti nel nuovo resolver:
1. La condizione USA cercava la sottostringa `NYSE` ovunque nel nome della borsa: classificava quindi `Nyse Euronext - Euronext Paris` come USA e restituiva il ticker senza `.PA`.
2. I ticker londinesi che terminano con punto (es. `RR.`, `BP.`, `NG.`) producevano un doppio punto prima di `.L`.

Correzione applicata nel commit `b8152bb66bf6b50afe1a08127584bf779b33a0aa`:
- NYSE riconosciuto solo tramite identificatori esatti/iniziali USA, senza confondere NYSE Euronext;
- rimozione del punto terminale dal ticker prima di aggiungere il suffisso di borsa.

Il workflow #25 (`47566633560`) ha acquisito correttamente lo snapshot ufficiale e sta ricalcolando la ricostruzione. Il suo risultato non è ancora disponibile. La baseline #24 è conservata come prova della regressione e non va usata come modello.
