# IWMO ETF — modello di incremento dell'esposizione

Data analisi: 2026-12-06. Dataset interno aggiornato il 2026-12-04, ultimo prezzo 2026-12-03.

## Scopo
Il modulo decide esclusivamente se mantenere, aggiungere una tranche o attendere. Nessun ordine automatico e nessun segnale di vendita della posizione esistente. Il prezzo di carico serve per il P/L personale, non è un segnale tecnico.

## Lettura provvisoria
Dati interni al 2026-12-03:
- Chiusura 95.01; SMA50 97.39; SMA200 96.38.
- KAMA fast 92.38; KAMA slow 92.19.
- RSI14 47.88; AO +1.73; Efficiency Ratio 0.153.
- Forza relativa IWMO/SWDA: -8.34% a 3 mesi, -10.59% a 6 mesi, -1.64% a 12 mesi.
- Rapporto IWMO/SWDA risalito da 0.69588 (24 novembre) a 0.72565 (3 dicembre), ma ancora sotto la media a 63 sedute (0.76127).
- Ultimo segnale KAMA5 archiviato: BUY del 30 novembre; non basta da solo per autorizzare un incremento.

Prezzo esterno osservato il 4 dicembre: 94.03. Alcuni aggregatori tecnici mostrano medie mobili sensibilmente diverse da quelle ricostruite dal repository. Prima di rendere operativo il segnale, riconciliare listing, valuta, serie rettificata/non rettificata e convenzione delle medie. Finché la discrepanza resta, mantenere lo stato non confermato.

**Giudizio provvisorio: MANTIENI / ATTENDI, non aumentare ancora.** Il recupero di breve è visibile (prezzo sopra KAMA e AO positivo), ma il dataset interno mostra prezzo sotto SMA50 e SMA200; la forza relativa a 3 e 6 mesi è negativa e il rapporto IWMO/SWDA è sotto la media a 63 sedute. È un rimbalzo in formazione, non una ripresa relativa confermata. Lettura tecnica, non ordine.

## Architettura dei segnali
Separare quattro blocchi per evitare indicatori ridondanti:
1. Trend primario (40%): prezzo vs SMA200, pendenza SMA200, SMA50 vs SMA200.
2. Trend tattico (25%): KAMA fast/slow, prezzo vs KAMA, AO e persistenza per almeno 2 chiusure.
3. Forza relativa (25%): IWMO/SWDA a 1, 3 e 6 mesi, rapporto vs media a 63 sedute e pendenza.
4. Rischio/estensione (10%): RSI14, ATR% e distanza da SMA50/SMA200.

Pesi e soglie sono ipotesi da validare walk-forward, non parametri già ottimizzati.

## Regole solo lato acquisto
- AUMENTA: prezzo sopra SMA200, SMA200 non discendente, KAMA fast > slow, rapporto IWMO/SWDA sopra media 63 sedute e in miglioramento; conferma per almeno 2 chiusure. Prima tranche parziale.
- ACCUMULA SU RITRACCIAMENTO: trend primario ancora positivo, prezzo verso SMA50/KAMA slow, RSI non in deterioramento strutturale e forza relativa senza nuovi minimi. Tranche ridotta.
- MANTIENI: segnali discordanti o rimbalzo di breve senza conferma relativa.
- ATTENDI: prezzo sotto SMA200 con SMA200 discendente, KAMA fast < slow e forza relativa in ulteriore deterioramento.

RSI ipervenduto non è un acquisto automatico. Non aumentare solo perché la posizione è in perdita.

## Validazione obbligatoria
Segnale alla chiusura, esecuzione dalla seduta successiva. Confrontare con Buy & Hold e allocazione statica; includere costi, turnover, CAGR, rendimento, max drawdown, Sharpe, tempo investito e rendimento incrementale per tranche. Test walk-forward cronologico e sensibilità parametri. Valutare IWMO/SWDA e benchmark globale per evitare incrementi quando il fattore momentum perde leadership. Nessuna promozione a operativo senza miglioramento robusto del rischio rispetto a Buy & Hold.

## Dati per dimensionare l'incremento
Per stabilire importi in euro servono controvalore attuale IWMO, prezzo medio di carico e peso IWMO sul portafoglio finanziario complessivo. Senza questi dati non si dimensiona la tranche.
