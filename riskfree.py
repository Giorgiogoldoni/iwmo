"""Local risk-free rates for MSCI Momentum proxy calculations.
FRED/ OECD series are used where available; exact Appendix IV rates are marked as exact or proxy.
"""
import io
import requests
import pandas as pd

COUNTRY_SERIES = {
    "United States": ("DGS3MO", "US 3-month Treasury bill", "exact"),
    "United Kingdom": ("IUDSOIA", "SONIA overnight", "exact"),
    "Japan": ("IRSTCI01JPM156N", "Japan overnight call money proxy for TONA", "proxy"),
    "Canada": ("IR3TIB01CAM156N", "Canadian 3-month bank bill", "exact"),
    "Switzerland": ("IR3TIB01CHM156N", "Swiss 3-month interbank proxy for SARON", "proxy"),
    "Australia": ("IRSTCI01AUM156N", "Australian overnight call money proxy for AONIA", "proxy"),
    "Eurozone": ("EURIBOR3M", "Euribor 3-month (delayed EMMI fixings)", "exact"),
    "Sweden": ("IR3TIB01SEM156N", "Swedish 3-month STIBOR proxy", "proxy"),
    "Denmark": ("IR3TIB01DKM156N", "Danish 3-month interbank proxy", "proxy"),
    "Norway": ("IRSTCI01NOM156N", "Norwegian overnight call money proxy", "proxy"),
    "New Zealand": ("IR3TIB01NZM156N", "New Zealand 3-month interbank proxy", "proxy"),
}
EURO_COUNTRIES = {
    "Austria","Belgium","Finland","France","Germany","Greece","Ireland","Italy",
    "Netherlands","Portugal","Spain"
}

def country_for_location(location):
    loc=str(location or "").strip()
    if loc in EURO_COUNTRIES:
        return "Eurozone"
    return loc if loc in COUNTRY_SERIES else None

def load_local_rate_series(start_date, end_date):
    ids=sorted({v[0] for v in COUNTRY_SERIES.values() if v[0]!="EURIBOR3M"})
    result={}
    metadata={}
    for sid in ids:
        url=f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start_date}&coed={end_date}"
        try:
            r=requests.get(url,timeout=35)
            r.raise_for_status()
            df=pd.read_csv(io.StringIO(r.text))
            if df.empty or len(df.columns)<2:
                raise ValueError("empty FRED CSV")
            date_col=df.columns[0]
            value_col=sid if sid in df.columns else df.columns[1]
            dates=pd.to_datetime(df[date_col],errors="coerce")
            values=pd.to_numeric(df[value_col],errors="coerce")
            series=pd.Series(values.values,index=dates).dropna().sort_index()
            if series.empty:
                raise ValueError("no numeric observations")
            result[sid]=series
            metadata[sid]={"status":"ok","observations":len(series),
                           "last_date":str(series.index.max().date())}
        except Exception as e:
            metadata[sid]={"status":"missing","error":str(e)[:200]}
            print("Risk-free series unavailable",sid,repr(e))
    # Current daily Euribor 3M fixings; FRED's older OECD proxy series ended in Jan 2026.
    try:
        url="https://www.euriborday.com/data/euribor-3m.csv"
        r=requests.get(url,timeout=35)
        r.raise_for_status()
        df=pd.read_csv(io.StringIO(r.text))
        date_col=next(c for c in df.columns if "date" in str(c).lower())
        value_cols=[c for c in df.columns if c!=date_col]
        if not value_cols: raise ValueError("Euribor CSV has no rate column")
        value_col=value_cols[0]
        dates=pd.to_datetime(df[date_col],errors="coerce")
        values=pd.to_numeric(df[value_col],errors="coerce")
        series=pd.Series(values.values,index=dates).dropna().sort_index()
        series=series[(series.index>=pd.Timestamp(start_date))&(series.index<=pd.Timestamp(end_date))]
        if series.empty: raise ValueError("no Euribor observations in requested range")
        result["EURIBOR3M"]=series
        metadata["EURIBOR3M"]={"status":"ok","observations":len(series),
          "last_date":str(series.index.max().date()),
          "source":"EuriborDay delayed EMMI fixings via Deutsche Bundesbank"}
    except Exception as e:
        metadata["EURIBOR3M"]={"status":"missing","error":str(e)[:200]}
        print("Risk-free series unavailable EURIBOR3M",repr(e))
    return result,metadata

def risk_free_for_location(location, rates, as_of):
    country=country_for_location(location)
    if not country:
        return {"rf_6m":0.0,"rf_12m":0.0,"country":None,"series_id":None,
                "status":"missing_location","source_type":None}
    sid,label,kind=COUNTRY_SERIES[country]
    series=rates.get(sid)
    if series is None:
        return {"rf_6m":0.0,"rf_12m":0.0,"country":country,"series_id":sid,
                "status":"missing_series","source_type":kind}
    t=pd.Timestamp(as_of)
    end=t-pd.DateOffset(months=1)
    starts={6:t-pd.DateOffset(months=7),12:t-pd.DateOffset(months=13)}
    rfs={};avgs={};statuses={}
    for horizon,start in starts.items():
        window=series[(series.index>start)&(series.index<=end)]
        min_obs=5 if horizon==6 else 10
        if len(window)<min_obs:
            rfs[horizon]=0.0;avgs[horizon]=None;statuses[horizon]="insufficient_history"
        else:
            avg=float(window.mean())/100.0
            rfs[horizon]=((1.0+avg)**(horizon/12.0))-1.0
            avgs[horizon]=avg*100.0;statuses[horizon]="ok"
    status="ok" if all(v=="ok" for v in statuses.values()) else ("partial" if any(v=="ok" for v in statuses.values()) else "insufficient_history")
    return {"rf_6m":rfs[6],"rf_12m":rfs[12],"country":country,
            "series_id":sid,"series_label":label,"status":status,"source_type":kind,
            "avg_rate_6m_annual_pct":avgs[6],"avg_rate_12m_annual_pct":avgs[12],
            "horizon_status":statuses}
