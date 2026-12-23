"""Stellar payout reconciliation core. Python stdlib only, read-only, no keys."""
import csv, hashlib, io, json, re, urllib.request, zipfile
from decimal import Decimal, InvalidOperation
from xml.sax.saxutils import escape

ALIASES = {
 "reference": ["reference","ref","memo","invoice","invoice_id","payment_id","参考号","单号","发票号","备注"],
 "payee": ["payee","name","recipient","employee","姓名","收款人","员工"],
 "address": ["address","destination","account","wallet","stellar_address","地址","钱包地址","收款地址"],
 "asset": ["asset","asset_code","currency","币种","资产"],
 "amount": ["amount","value","total","金额","应付金额","付款金额"],
 "tx_hash": ["tx_hash","transaction_hash","hash","交易哈希"],
 "date": ["date","created_at","time","日期","时间"],
}
def norm(h): return re.sub(r"[^a-z0-9\u4e00-\u9fff]","",str(h).strip().lower())
ALIAS_MAP={norm(a):k for k,v in ALIASES.items() for a in v}
def clean_amount(v):
    s=str(v).strip().replace(",","").replace("¥","").replace("$","").replace("USDC","").replace("XLM","").strip()
    if s.startswith("(") and s.endswith(")"): s="-"+s[1:-1]
    return Decimal(s)
def read_rows(text):
    sample=text[:2048]
    delim="\t" if sample.count("\t")>sample.count(",") else ","
    rows=list(csv.DictReader(io.StringIO(text),delimiter=delim))
    out=[]
    for i,r in enumerate(rows,2):
        d={"_row":i}
        for k,v in r.items():
            key=ALIAS_MAP.get(norm(k or ""))
            if key and v not in (None,""): d[key]=str(v).strip()
        out.append(d)
    return out
def parse_expected(text):
    items,errors=[],[]
    seen=set()
    for r in read_rows(text):
        try:
            amt=clean_amount(r["amount"])
            if amt<=0: raise ValueError("amount must be positive")
        except Exception as e:
            errors.append({**r,"error":f"bad amount: {e}"}); continue
        ref=r.get("reference","").strip()
        if ref and ref in seen:
            errors.append({**r,"error":"duplicate reference in expected file"}); continue
        seen.add(ref)
        items.append({"reference":ref,"payee":r.get("payee",""),"address":r.get("address","").upper(),
                      "asset":(r.get("asset") or "XLM").upper(),"amount":amt,"row":r["_row"]})
    return items,errors
def parse_payments(text):
    text=text.strip()
    if text.startswith("{") or text.startswith("["):
        data=json.loads(text)
        recs=data.get("_embedded",{}).get("records",data) if isinstance(data,dict) else data
        out=[]
        for r in recs:
            if r.get("type") not in (None,"payment","create_account"): continue
            out.append({"reference":str(r.get("memo") or r.get("reference") or ""),"address":str(r.get("to") or r.get("address") or "").upper(),
              "asset":("XLM" if r.get("asset_type")=="native" else str(r.get("asset_code") or r.get("asset") or "XLM")).upper(),
              "amount":clean_amount(r.get("amount") or r.get("starting_balance") or 0),
              "tx_hash":r.get("transaction_hash") or r.get("tx_hash") or "","date":r.get("created_at") or r.get("date") or ""})
        return out
    out=[]
    for r in read_rows(text):
        try: amt=clean_amount(r["amount"])
        except Exception: continue
        out.append({"reference":r.get("reference",""),"address":r.get("address","").upper(),
          "asset":(r.get("asset") or "XLM").upper(),"amount":amt,"tx_hash":r.get("tx_hash",""),"date":r.get("date","")})
    return out
def fetch_horizon_payments(account, network="testnet", limit=100):
    """Read-only public Horizon fetch. No keys, no signing, no funds moved."""
    base="https://horizon-testnet.stellar.org" if network=="testnet" else "https://horizon.stellar.org"
    url=f"{base}/accounts/{account}/payments?limit={limit}&order=desc"
    with urllib.request.urlopen(url,timeout=20) as resp:
        return parse_payments(resp.read().decode())
def reconcile(expected,payments,tolerance=Decimal("0.0000001")):
    used=set(); results=[]; exceptions=[]
    by_ref={}
    for i,p in enumerate(payments):
        if p["reference"]: by_ref.setdefault(p["reference"].strip().lower(),[]).append(i)
    for e in expected:
        cand=[i for i in by_ref.get(e["reference"].strip().lower(),[]) if i not in used] if e["reference"] else []
        method="reference"
        if not cand:
            cand=[i for i,p in enumerate(payments) if i not in used and p["address"]==e["address"] and p["asset"]==e["asset"]]
            method="address+asset"
        if not cand:
            results.append({**e,"status":"MISSING","paid":Decimal(0),"diff":-e["amount"],"tx_hash":"","method":""})
            exceptions.append({"type":"MISSING","reference":e["reference"],"detail":"no matching Stellar payment found"}); continue
        # prefer exact amount, else closest
        cand.sort(key=lambda i: abs(payments[i]["amount"]-e["amount"]))
        i=cand[0]; used.add(i); p=payments[i]; diff=p["amount"]-e["amount"]
        if p["asset"]!=e["asset"]: status="ASSET_MISMATCH"
        elif e["address"] and p["address"] and p["address"]!=e["address"]: status="ADDRESS_MISMATCH"
        elif abs(diff)<=tolerance: status="MATCHED"
        elif diff<0: status="UNDERPAID"
        else: status="OVERPAID"
        results.append({**e,"status":status,"paid":p["amount"],"diff":diff,"tx_hash":p["tx_hash"],"method":method})
        if status!="MATCHED":
            exceptions.append({"type":status,"reference":e["reference"],"detail":f"expected {e['amount']} {e['asset']}, paid {p['amount']} {p['asset']}, tx {p['tx_hash']}"})
        for j in cand[1:]:
            if payments[j]["amount"]==e["amount"] and j not in used:
                exceptions.append({"type":"POSSIBLE_DUPLICATE","reference":e["reference"],"detail":f"extra equal payment tx {payments[j]['tx_hash']}"})
    for i,p in enumerate(payments):
        if i not in used:
            exceptions.append({"type":"UNMATCHED_PAYMENT","reference":p["reference"],"detail":f"{p['amount']} {p['asset']} to {p['address']} tx {p['tx_hash']}"})
    summary={}
    for r in results: summary[r["status"]]=summary.get(r["status"],0)+1
    summary["exceptions"]=len(exceptions)
    summary["expected_total"]=str(sum((r["amount"] for r in results),Decimal(0)))
    summary["paid_total"]=str(sum((r["paid"] for r in results),Decimal(0)))
    return results,exceptions,summary
def _s(v): return str(v)
def write_csv(path,rows,fields):
    with open(path,"w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader()
        for r in rows: w.writerow({k:_s(r.get(k,"")) for k in fields})
def _sheet_xml(rows):
    out=['<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>']
    for ri,row in enumerate(rows,1):
        out.append(f'<row r="{ri}">')
        for ci,val in enumerate(row):
            col=""; n=ci+1
            while n: n,rem=divmod(n-1,26); col=chr(65+rem)+col
            out.append(f'<c r="{col}{ri}" t="inlineStr"><is><t>{escape(_s(val))}</t></is></c>')
        out.append("</row>")
    out.append("</sheetData></worksheet>"); return "".join(out)
def write_xlsx(path,sheets):
    names=list(sheets)
    ct=['<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
    for i in range(len(names)): ct.append(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    ct.append("</Types>")
    wb=['<?xml version="1.0"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    rels=['<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>']
    wbrels=['<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i,n in enumerate(names,1):
        wb.append(f'<sheet name="{escape(n)}" sheetId="{i}" r:id="rId{i}"/>')
        wbrels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
    wb.append("</sheets></workbook>"); wbrels.append("</Relationships>")
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml","".join(ct)); z.writestr("_rels/.rels","".join(rels))
        z.writestr("xl/workbook.xml","".join(wb)); z.writestr("xl/_rels/workbook.xml.rels","".join(wbrels))
        for i,n in enumerate(names,1): z.writestr(f"xl/worksheets/sheet{i}.xml",_sheet_xml(sheets[n]))
def evidence_hash(results,exceptions):
    payload=json.dumps({"r":[{k:_s(v) for k,v in r.items()} for r in results],"e":exceptions},sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()
