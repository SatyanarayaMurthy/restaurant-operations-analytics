from pathlib import Path
import argparse
import numpy as np
import pandas as pd
from common import export, require
def validate(d,columns,key,nonnegative,allow_null=()):
    require(d,columns)
    if d.empty:raise ValueError("Empty data")
    if d[[c for c in columns if c not in allow_null]].isna().any().any():raise ValueError("Unexpected missing value")
    if key and d[key].duplicated().any():raise ValueError("Duplicate primary key")
    for col in columns:
        if col not in allow_null and pd.api.types.is_numeric_dtype(d[col]) and not np.isfinite(d[col]).all():raise ValueError("Non-finite field: "+col)
    for col in nonnegative:
        if not pd.api.types.is_numeric_dtype(d[col]) or not np.isfinite(d[col]).all() or (d[col]<0).any():raise ValueError("Invalid numeric field: "+col)


def demo():
    r=np.random.default_rng(42);n=600
    return pd.DataFrame({"order_id":range(n),"hour":r.integers(9,22,n),"channel":r.choice(["dine-in","takeaway","delivery"],n),"category":r.choice(["mains","sides","drinks"],n),"amount":r.integers(80,900,n),"service_minutes":r.integers(4,65,n)})
def analyze(d):
    validate(d,["order_id","hour","channel","category","amount","service_minutes"],"order_id",["amount","service_minutes"])
    if not d.hour.between(0,23).all():raise ValueError("Invalid hour")
    d=d.copy();d["slow"]=(d.service_minutes>30).astype(int)
    hourly=d.groupby("hour").agg(orders=("order_id","size"),revenue=("amount","sum"),slow_pct=("slow","mean")).reset_index();hourly.slow_pct*=100
    category=d.groupby("category").agg(revenue=("amount","sum"),orders=("order_id","size")).reset_index()
    channel=d.groupby("channel").agg(orders=("order_id","size"),median_minutes=("service_minutes","median")).reset_index()
    cards={"Orders":len(d),"Sales (INR)":float(d.amount.sum()),"Median service minutes":float(d.service_minutes.median()),"Slow orders (%)":round(100*d.slow.mean(),2)}
    return cards,{"hourly":hourly,"category":category,"channel":channel},[("Hourly order demand","hourly","hour","orders","line"),("Revenue by category","category","category","revenue","bar"),("Service minutes by channel","channel","channel","median_minutes","bar")],d

TITLE='Restaurant Operations Analytics'
GOAL='Measure service duration, sales mix, demand and staffing pressure.'
NOTES='Synthetic restaurant transactions, not a specific business. Slow is defined as over 30 minutes; investigate staffing before acting.'

def run(d,out,source):
    cards,tables,charts,clean=analyze(d)
    return export(TITLE,GOAL,source,cards,tables,charts,[NOTES,"Inspect the exported tables and reconcile totals before drawing conclusions."],out,{"source_rows":clean,**tables})
if __name__=="__main__":
    p=argparse.ArgumentParser(description=GOAL)
    p.add_argument("--input",type=Path,help="CSV matching the sample schema")
    p.add_argument("--out",type=Path,default=Path("output"))
    p.add_argument("--write-demo",type=Path,help="Write reproducible synthetic input CSV")
    a=p.parse_args()
    d=pd.read_csv(a.input) if a.input else demo()
    if a.write_demo:
        a.write_demo.parent.mkdir(parents=True,exist_ok=True);demo().to_csv(a.write_demo,index=False)
    run(d,a.out,"User-supplied CSV (not independently verified)" if a.input else "Deterministic synthetic demonstration; not historical observations")
