"""Bounded OFX 2 XML statement preview; no URLs, credentials or bank API access."""
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
import re
import xml.etree.ElementTree as ET
from .file_management import _regular_path
from .finance import CURRENCIES,money

@dataclass(frozen=True)
class OfxTransaction:
    day:str
    description:str
    amount:Decimal
    external_id:str

@dataclass(frozen=True)
class OfxStatement:
    currency:str
    rows:tuple[OfxTransaction,...]


def read_ofx(path):
    path=_regular_path(path)
    with path.open("rb") as file:
        raw=file.read(5*1024*1024+1)
    if len(raw)>5*1024*1024:
        raise ValueError("OFX exceeds 5 MiB.")
    try:text=raw.decode("utf-8-sig")
    except UnicodeError as exc:raise ValueError("Use UTF-8 OFX 2 XML.") from exc
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)",text,re.I):
        raise ValueError("OFX declarations and external entities are not supported.")
    try:root=ET.fromstring(text)
    except ET.ParseError as exc:raise ValueError("Use OFX 2 XML; older SGML files are unsupported.") from exc
    if root.tag!="OFX":raise ValueError("Not an OFX XML statement.")
    statements=[*root.findall(".//STMTRS"),*root.findall(".//CCSTMTRS")]
    if len(statements)!=1:
        raise ValueError("Choose an OFX file containing one bank or credit-card statement.")
    statement=statements[0]
    currency=statement.findtext("CURDEF","").strip().upper()
    if currency not in CURRENCIES:
        raise ValueError("Unsupported or missing statement currency.")
    transactions=statement.find("BANKTRANLIST")
    if transactions is None:raise ValueError("Missing posted transaction list.")
    rows=[]
    for item in transactions.findall("STMTTRN"):
        if len(rows)>=5000:raise ValueError("OFX exceeds 5,000 transactions.")
        day=item.findtext("DTPOSTED","")
        if not re.fullmatch(r"[0-9]{8}(?:[0-9]{6}(?:\.[0-9]+)?(?:\[[^\]\r\n]{1,30}\])?)?",day):
            raise ValueError("Invalid posted date.")
        day=datetime.strptime(day[:8],"%Y%m%d").date().isoformat()
        ident=item.findtext("FITID","").strip()
        description=(item.findtext("NAME","").strip() or item.findtext("MEMO","").strip())
        description=" ".join(description.split())
        if not ident or len(ident)>200 or not 1<=len(description)<=200:
            raise ValueError("Missing or oversized transaction identifier/description.")
        if item.find("CURRENCY") is not None or item.find("ORIGCURRENCY") is not None:
            raise ValueError("Per-transaction currency conversion is not supported.")
        amount=money(item.findtext("TRNAMT",""))
        rows.append(OfxTransaction(day,description,amount,"OFX:"+ident))
    return OfxStatement(currency,tuple(rows))


def import_statement(ledger,account_id,statement,approved=False,auto_category=False):
    if approved is not True:raise PermissionError("Explicit statement import approval required.")
    accounts={row["id"]:row for row in ledger.accounts()}
    if account_id not in accounts or accounts[account_id]["currency"]!=statement.currency:
        raise ValueError("Selected account currency does not match statement.")
    history=ledger._category_history(account_id) if auto_category else {}
    prepared=[]
    import json
    for row in statement.rows:
        suggested=ledger._suggest(history,row.day,row.description,row.amount) if auto_category else None
        title,record=ledger._validated(account_id,row.day,row.description,row.amount,suggested or "",row.external_id)
        if suggested:record["auto_category"]=True
        prepared.append((title,json.dumps(record),"transaction"))
    def fingerprint(row):
        if row["category"]!="transaction":return None
        record=json.loads(row["content"])
        return record["fingerprint"] if record["account"]==account_id else None
    return ledger.store.insert_batch(prepared,fingerprint)
