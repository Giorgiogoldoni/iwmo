#!/usr/bin/env python3
"""Inspect archived IWMO holdings workbook for point-in-time portfolio history."""
import json
from pathlib import Path
from datetime import datetime, date
import pandas as pd

src=Path("holdings/IWMO_holdings_history.xlsx")
out=Path("holdings/iwmo_history_workbook_audit.json")
if not src.exists():
    raise FileNotFoundError(src)
book=pd.ExcelFile(src)
report={"source":str(src),"generated_at":datetime.utcnow().isoformat()+"Z","sheets":[]}
for sheet in book.sheet_names:
    df=pd.read_excel(src,sheet_name=sheet,header=None)
    info={"sheet":sheet,"rows":int(df.shape[0]),"columns":int(df.shape[1]),
          "preview":df.head(12).where(pd.notna(df),None).values.tolist()}
    date_candidates=[]
    for col in df.columns:
        vals=df[col].dropna().astype(str)
        matches=[v for v in vals if any(y in v for y in ("2024","2025","2026","2027"))]
        if matches:
            date_candidates.extend(matches[:30])
    info["date_like_values"]=list(dict.fromkeys(date_candidates))[:100]
    report["sheets"].append(info)
out.write_text(json.dumps(report,ensure_ascii=False,indent=2,default=str),encoding="utf-8")
print(json.dumps({"sheets":[{"sheet":x["sheet"],"rows":x["rows"],"columns":x["columns"],"date_like_values":x["date_like_values"][:20]} for x in report["sheets"]]},ensure_ascii=False))
