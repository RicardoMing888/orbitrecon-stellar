#!/usr/bin/env python3
"""OrbitRecon CLI: messy payout sheet -> Stellar payment reconciliation.
Offline by default (sample/payment file). Optional read-only Horizon fetch.
Never holds keys, never signs, never moves funds."""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import *

def main():
    ap=argparse.ArgumentParser(description="Stellar payout reconciliation (read-only)")
    ap.add_argument("--expected",default="samples/expected_messy.csv")
    ap.add_argument("--payments",default="samples/payments_horizon_like.json",help="CSV or Horizon-like JSON")
    ap.add_argument("--horizon-account",help="fetch payments read-only from Horizon for this public account instead of --payments")
    ap.add_argument("--network",choices=["testnet","mainnet"],default="testnet")
    ap.add_argument("--out",default="output")
    a=ap.parse_args()
    expected,errors=parse_expected(open(a.expected,encoding="utf-8-sig").read())
    if a.horizon_account:
        payments=fetch_horizon_payments(a.horizon_account,a.network)
        source=f"Horizon {a.network} account {a.horizon_account} (read-only)"
    else:
        payments=parse_payments(open(a.payments,encoding="utf-8-sig").read())
        source=f"local file {a.payments} (offline demo data, NOT live Stellar)"
    results,exceptions,summary=reconcile(expected,payments)
    for e in errors: exceptions.append({"type":"INPUT_ERROR","reference":e.get("reference",""),"detail":e["error"]})
    summary["exceptions"]=len(exceptions); summary["source"]=source
    summary["evidence_sha256"]=evidence_hash(results,exceptions)
    os.makedirs(a.out,exist_ok=True)
    fields=["reference","payee","address","asset","amount","paid","diff","status","method","tx_hash"]
    write_csv(os.path.join(a.out,"reconciliation.csv"),results,fields)
    write_csv(os.path.join(a.out,"exceptions.csv"),exceptions,["type","reference","detail"])
    write_xlsx(os.path.join(a.out,"reconciliation.xlsx"),{
        "Reconciliation":[fields]+[[r.get(k,"") for k in fields] for r in results],
        "Exceptions":[["type","reference","detail"]]+[[e["type"],e["reference"],e["detail"]] for e in exceptions],
        "Summary":[["key","value"]]+[[k,v] for k,v in summary.items()]})
    json.dump(summary,open(os.path.join(a.out,"summary.json"),"w"),indent=2,ensure_ascii=False)
    print(json.dumps(summary,indent=2,ensure_ascii=False))
    print(f"Wrote {a.out}/reconciliation.xlsx, reconciliation.csv, exceptions.csv, summary.json")
if __name__=="__main__": main()
