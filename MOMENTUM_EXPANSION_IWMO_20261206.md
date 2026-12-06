# IWMO — Espansione del ranking momentum (40–200)
**Data analisi:** 6 dicembre 2026  
**Snapshot IWMO:** 2026-12-05T19:12:12.201934+00:00  
**Universo proxy:** iShares Core MSCI World UCITS ETF (SWDA), ISIN IE00B4L5Y983

## Obiettivo
Verificare fino a che punto il ranking momentum indipendente individua titoli già detenuti da IWMO e quando iniziano a comparire azioni assenti dall'ETF.

## Metodo
- Universo: titoli azionari presenti nel proxy SWDA, 1214 posizioni.
- Filtri: rendimento a 6 mesi > 0; rendimento a 12 mesi > 0; volatilità settimanale annualizzata a 3 anni <= 60%; ISIN e rank disponibili.
- Ordinamento: `parent_proxy_rank` del modello momentum già presente nel repository.
- Matching: ISIN esatto contro le 351 posizioni azionarie dello snapshot ufficiale IWMO.
- Nessun tetto settoriale aggiuntivo in questa espansione. È quindi un ranking puro del modello, distinto dal portafoglio 40 titoli precedente, che aveva massimo 6 titoli per settore.

Il metodo momentum di partenza è: 6m/12m unadjusted local Close price return excluding latest month; 3y weekly volatility adjustment; cross-sectional z-scores across available SWDA universe; equal 50/50; final standardization and +/-3 winsorization; score transformation; pure top-347 rank selection; weights = SWDA parent proxy weight x Momentum Score, with both uncapped and hypothetical 5% issuer-cap scenarios. Buffer variant: top 50% ranks prioritized, then current IWMO members in the 150% rank buffer, then fill by rank.

## Risultati
| Universo | Già in IWMO | Fuori IWMO | Copertura | Peso aggregato IWMO dei match |
|---:|---:|---:|---:|---:|
| 40 | 40 | 0 | 100.00% | 17.185% |
| 60 | 60 | 0 | 100.00% | 24.463% |
| 80 | 79 | 1 | 98.75% | 28.333% |
| 100 | 98 | 2 | 98.00% | 34.384% |
| 150 | 144 | 6 | 96.00% | 44.660% |
| 200 | 182 | 18 | 91.00% | 55.507% |

### Prima evidenza
- I primi 60 titoli filtrati sono tutti presenti in IWMO.
- La prima assenza compare al rango modello 80: MCKESSON CORP.
- Nei primi 100, i titoli assenti sono MCK (MCKESSON CORP), BRK B (BERKSHIRE HATHAWAY INC CLASS B).
- Nei primi 200 si contano 18 assenze.

## Titoli assenti da IWMO nei primi 200
| Rank modello | Ticker | Società | Settore | 6m | 12m | Vol. 3a |
|---:|---|---|---|---:|---:|---:|
| 80 | MCK | MCKESSON CORP | Health Care | 43.81% | 30.37% | 25.69% |
| 87 | BRK B | BERKSHIRE HATHAWAY INC CLASS B | Financials | 23.26% | 21.74% | 15.89% |
| 107 | HNR1 | HANNOVER RUECK | Financials | 30.38% | 22.66% | 19.90% |
| 132 | CHD | CHURCH AND DWIGHT | Consumer Staples | 17.98% | 29.84% | 17.79% |
| 141 | MRSH | MARSH | Financials | 28.36% | 18.77% | 19.03% |
| 148 | AENA | AENA SME SA | Industrials | 22.49% | 26.15% | 19.20% |
| 163 | TLX | TALANX AG | Financials | 30.02% | 27.20% | 24.22% |
| 165 | ROP | ROPER TECHNOLOGIES | Information Technology | 40.53% | 9.74% | 23.09% |
| 169 | CL | COLGATE-PALMOLIVE | Consumer Staples | 12.02% | 31.72% | 17.36% |
| 171 | FTS | FORTIS | Utilities | 11.97% | 20.42% | 13.29% |
| 178 | G1A | GEA GROUP AG | Industrials | 28.60% | 16.17% | 20.06% |
| 182 | ALL | ARISTOCRAT LEISURE | Consumer Discretionary | 44.06% | 5.48% | 24.02% |
| 186 | NSIS B | NOVOZYMES B | Materials | 28.66% | 22.71% | 22.82% |
| 187 | WCN | WASTE CONNECTIONS | Industrials | 28.07% | 12.80% | 18.87% |
| 194 | AI | LAIR LIQUIDE SOCIETE ANONYME POUR | Materials | 17.89% | 22.95% | 17.94% |
| 198 | ECL | ECOLAB | Materials | 19.58% | 22.36% | 18.88% |
| 200 | HEIA | HEINEKEN NV | Consumer Staples | 30.34% | 20.58% | 23.88% |
| 203 | COR | CENCORA | Health Care | 40.06% | 3.83% | 22.58% |

## Titoli con peso IWMO più basso nel top 200
| Rank modello | Ticker | Società | 6m | 12m | Peso IWMO | Rank IWMO |
|---:|---|---|---:|---:|---:|---:|
| 152 | EVO | EVOLUTION | 38.77% | 33.84% | 0.01344% | 148 |
| 122 | 9107 | KAWASAKI KISEN LTD | 40.70% | 61.39% | 0.01349% | 119 |
| 15 | DEMANT | DEMANT | 58.40% | 72.78% | 0.01553% | 17 |
| 206 | 2801 | KIKKOMAN CORP | 22.12% | 38.94% | 0.01623% | 187 |
| 199 | BMED | BANCA MEDIOLANUM | 21.36% | 30.64% | 0.01635% | 184 |
| 151 | EVK | EVONIK INDUSTRIES AG | 20.56% | 54.82% | 0.01666% | 139 |
| 157 | SW | SODEXO SA | 31.75% | 32.44% | 0.01753% | 153 |
| 120 | MAERSK A | A P MOLLER MAERSK | 48.13% | 54.80% | 0.01780% | 121 |
| 184 | 4768 | OTSUKA CORP | 29.10% | 24.53% | 0.01834% | 178 |
| 12 | LOTB | LOTUS BAKERIES NV | 34.10% | 85.51% | 0.01907% | 11 |
| 46 | KESKOB | KESKO CORP CLASS B | 26.42% | 42.27% | 0.01909% | 45 |
| 164 | 4188 | MITSUBISHI CHEMICAL GROUP | 27.23% | 38.62% | 0.01918% | 163 |
| 177 | WN | GEORGE WESTON | 15.43% | 27.15% | 0.01978% | 168 |
| 111 | 9843 | NITORI HOLDINGS | 49.44% | 38.53% | 0.02070% | 115 |
| 39 | BCVN | BC VAUD N | 21.74% | 47.84% | 0.02105% | 39 |
| 86 | HEIO | HEINEKEN HOLDING NV | 33.86% | 31.01% | 0.02132% | 96 |
| 69 | HARL | HAREL INSURANCE INVESTMENTS & FINA | 22.75% | 36.09% | 0.02196% | 68 |
| 138 | CU | CANADIAN UTILITIES LTD CLASS A | 7.62% | 33.60% | 0.02262% | 116 |
| 191 | PSON | PEARSON PLC | 20.96% | 30.97% | 0.02265% | 177 |
| 59 | QIA | QIAGEN | 59.68% | 15.13% | 0.02394% | 71 |
| 129 | MAERSK B | A P MOLLER MAERSK B | 49.66% | 56.21% | 0.02510% | 133 |
| 90 | SY1 | SYMRISE AG | 32.34% | 36.78% | 0.02537% | 99 |
| 44 | ERF | EUROFINS SCIENTIFIC | 51.38% | 53.52% | 0.02540% | 47 |
| 146 | 1308 | SITC INTERNATIONAL HOLDINGS LTD | 41.00% | 65.77% | 0.02544% | 141 |
| 168 | EG | EVEREST GROUP | 19.72% | 34.41% | 0.02592% | 162 |
| 118 | SDLF | STANDARD LIFE PLC | 23.71% | 38.19% | 0.02617% | 112 |
| 54 | 7272 | YAMAHA MOTOR | 60.52% | 56.67% | 0.02620% | 58 |
| 106 | ASRNL | ASR NEDERLAND | 17.83% | 34.69% | 0.02647% | 101 |
| 150 | HEN3 | HENKEL & KGAA PREF AG | 32.14% | 17.23% | 0.02757% | 155 |
| 30 | 19 | SWIRE PACIFIC LTD A | 27.50% | 71.69% | 0.02762% | 27 |

## Interpretazione
Il risultato più importante non è che il modello trovi molti titoli nuovi: al contrario, la fascia alta è quasi interamente sovrapposta a IWMO. La differenza potenzialmente sfruttabile è nella graduazione dei pesi e nel ritardo di inclusione/esclusione: un titolo può avere momentum elevato nel proxy ma peso minimo nell'ETF.

L'assenza dal fondo non prova che MSCI/BlackRock abbia commesso un errore: la metodologia ufficiale considera anche liquidità, investibilità, turnover, buffer di revisione e pesi di indice. Inoltre il nostro universo SWDA è un proxy e non il file ufficiale MSCI.

## Limiti
- SWDA holdings are a practical investable proxy for MSCI World, not the official MSCI constituent file.
- Momentum data endpoint is lagged relative to the latest quote date because the methodology excludes the most recent month.
- Exact ISIN matching is used to avoid ticker and exchange suffix mismatches.
- A missing match means absent from this official IWMO holdings snapshot, not necessarily excluded from MSCI World or ineligible for a future review.
- Current cross-section only; this does not establish predictive performance or survivorship-free historical results.
- The 40-stock sector-capped portfolio previously published is a separate construction and must not be conflated with this uncapped ranked expansion.

## Fonti
- [iShares IWMO — pagina ufficiale](https://www.ishares.com/uk/professionals/en/products/270051/IWMO)
- [MSCI World Momentum Index — pagina ufficiale](https://www.msci.com/indexes/index/703755)
- Dati holdings e universo proxy archiviati in questo repository.
