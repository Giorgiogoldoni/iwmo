# IWMO — verifica incrociata copertura mercati e holdings
**Data verifica:** 6 dicembre 2026  
**Dati prezzi:** snapshot `holdings/asia_quotes.json` generato il 5 dicembre 2026, 11:06 UTC  
**Holdings di riferimento:** snapshot ufficiale BlackRock del 5 dicembre 2026, 19:12 UTC

## 1. Copertura delle quotazioni nei mercati aggiuntivi

L'universo aggiuntivo contiene 1.188 strumenti distribuiti tra Nasdaq 100, Asia sviluppata e Cina A-shares. La copertura delle quotazioni è elevata:

| Mercato | Universo | Quotazioni OK | Senza storico | Errori | Storico >= 3 anni |
|---|---:|---:|---:|---:|---:|
| Australia | 198 | 196 | 2 | 0 | 187 |
| Hong Kong | 88 | 87 | 1 | 0 | 86 |
| Giappone | 501 | 501 | 0 | 0 | 494 |
| Cina A-shares | 300 | 299 | 1 | 0 | 297 |
| Nasdaq 100 | 101 | 101 | 0 | 0 | 95 |
| **Totale** | **1.188** | **1.184** | **4** | **0** | **1.159** |

Le quattro serie senza storico sufficiente non sono errori di download. Il processo deve conservarle come osservazioni incomplete e ritentare in seguito, senza attribuire loro un momentum pari a zero.

## 2. Titoli IWMO intercettati dagli universi aggiuntivi

Matching disponibile nello snapshot:
- Nasdaq 100: 34 partecipazioni IWMO, tutte con quotazione valida.
- Asia sviluppata (Giappone, Australia e Hong Kong): 75 partecipazioni IWMO, tutte con quotazione valida.
- Cina A-shares: nessun match IWMO.

Il mancato match della Cina A-shares è coerente con la natura del MSCI World, che rappresenta mercati sviluppati e non include le azioni domestiche cinesi A-share. Non va interpretato come una lacuna di quotazione IWMO.

I 109 match complessivi tra Nasdaq e Asia sviluppata sono un sottoinsieme degli stessi titoli già inclusi nell'universo ufficiale IWMO: non vanno sommati ai 351 titoli IWMO per creare un universo artificiale.

## 3. Esempi di partecipazioni IWMO verificate

### Nasdaq
| Titolo | Peso IWMO | Momentum 6m | Momentum 12m | Rank proxy Nasdaq |
|---|---:|---:|---:|---:|
| Micron | 5,23493% | 19,34% | 239,21% | 6 |
| AMD | 4,10820% | 15,99% | 88,25% | 32 |
| Apple | 2,78258% | 21,78% | 30,39% | 22 |
| ASML | 2,21700% | -2,88% | 41,12% | 42 |
| Cisco | 1,96232% | 13,92% | 41,74% | 25 |
| Palo Alto Networks | 1,84949% | 89,48% | 58,76% | 5 |

### Asia sviluppata
| Titolo | Peso IWMO | Momentum 6m | Momentum 12m | Rank proxy regionale |
|---|---:|---:|---:|---:|
| Mitsubishi UFJ | 0,90295% | 22,09% | 49,21% | 107 |
| Recruit Holdings | 0,72800% | 140,54% | 125,58% | 3 |
| BHP Group | 0,65217% | 0,85% | 44,04% | 30 |
| Sumitomo Mitsui Financial | 0,61598% | 18,12% | 58,69% | 91 |
| Kioxia | 0,60918% | -9,05% | 351,18% | non disponibile |
| Advantest | 0,56683% | 9,91% | 97,99% | 170 |

I rank Nasdaq e regionali sono classifiche cross-sectional interne ai rispettivi universi di confronto. Non sono confrontabili direttamente tra mercati e non sono i punteggi ufficiali MSCI.

## 4. Implicazioni per la ricostruzione della metodologia

1. La copertura dei prezzi nei mercati extra-USA è già ampia: Giappone, Australia e Hong Kong non sono più un buco sistematico del sistema di quotazioni.
2. Il matching deve continuare a basarsi prioritariamente su ISIN e identificativi societari, non sul solo ticker: i codici locali possono essere numerici, cambiare per classe azionaria o avere suffissi specifici.
3. Il ranking regionale è utile per controllare i singoli titoli e scoprire anomalie di momentum, ma non deve essere fuso con il ranking SWDA/Parent: gli universi e le date di appartenenza non sono omogenei.
4. La Cina A-shares resta un universo di controllo esterno, non un bacino di candidati MSCI World.
5. Il passo successivo è costruire una tabella unica di audit per tutte le 351 azioni IWMO, con prezzo, data dell'ultima quotazione, momentum 6/12 mesi, volatilità, rank e fonte. I cinque titoli già identificati come privi di storico sufficiente devono rimanere esplicitamente marcati come tali.

## 5. Limiti e provenienza

- Le liste TOPIX 500, ASX 200, Hang Seng, CSI 300 e Nasdaq 100 sono proxy di mercato e non la membership storica ufficiale MSCI World.
- I dati di prezzo provengono da Yahoo Finance via yfinance.
- I rendimenti sono prezzi locali e non sottraggono il risk-free locale.
- I ranking regionali sono diagnostici e non replicano il punteggio MSCI.
- La data dei prezzi è precedente allo snapshot holdings; le due date sono riportate separatamente per evitare di presentare i dati come perfettamente sincronizzati.

**Conclusione:** la copertura di prezzo nei mercati asiatici sviluppati e nel Nasdaq è sostanzialmente risolta per i titoli IWMO intercettati. Il problema residuo non è trovare una quotazione per ogni mercato, ma ottenere un universo Parent storico ufficiale, un matching ISIN completo e un calcolo omogeneo del momentum per tutte le 351 azioni.
