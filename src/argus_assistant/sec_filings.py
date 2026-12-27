"""Read-only company filing metadata; no trading, news inference or scraping."""
from dataclasses import dataclass
from datetime import datetime,date,timezone
import http.client
import json
import re

HOST="data.sec.gov"
FORMS={"10-K":"Annual report","10-Q":"Quarterly report","8-K":"Current report",
       "20-F":"Foreign annual report","6-K":"Foreign issuer report","40-F":"Canadian annual report"}
LIMIT=4*1024*1024

@dataclass(frozen=True)
class Filing:
    form:str
    filing_date:str
    accession:str
    url:str

@dataclass(frozen=True)
class FilingPreview:
    cik:str
    name:str
    retrieved_at:str
    rows:tuple[Filing,...]


def cik_id(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9]{1,10}",value.strip()) or int(value)==0:
        raise ValueError("Enter a valid SEC CIK number.")
    return value.strip().zfill(10)


def contact_header(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9.\-]{1,180}\.[A-Za-z]{2,24}",value.strip()):
        raise ValueError("Provide a valid contact email for SEC fair-access identification.")
    return "ARGUS-Assistant "+value.strip()


def parse_filings(data,cik,now=None):
    now=now or datetime.now(timezone.utc)
    if not isinstance(data,dict) or str(data.get("cik","")).zfill(10)!=cik:
        raise ValueError("Unexpected issuer identity.")
    name=data.get("name")
    if not isinstance(name,str) or not 1<=len(name.strip())<=250:
        raise ValueError("Invalid issuer name.")
    recent=data.get("filings",{}).get("recent",{})
    columns=[recent.get(key) for key in ("form","filingDate","accessionNumber")]
    if any(not isinstance(col,list) or len(col)>2500 for col in columns) or len({len(col) for col in columns})!=1:
        raise ValueError("Unexpected SEC filing metadata.")
    rows=[]
    seen=set()
    for form,day,accession in zip(*columns):
        if not isinstance(form,str) or form.removesuffix("/A") not in FORMS:
            continue
        if not isinstance(day,str) or date.fromisoformat(day)>now.date() or not isinstance(accession,str) or not re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}",accession):
            raise ValueError("Invalid filing date or accession number.")
        if accession in seen:continue
        seen.add(accession)
        link=f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/{accession.replace('-','')}/{accession}-index.html"
        rows.append(Filing(form,day,accession,link))
    rows.sort(key=lambda row:row.filing_date,reverse=True)
    return FilingPreview(cik," ".join(name.split()),now.isoformat(),tuple(rows[:30]))


class SecClient:
    def fetch(self,cik,contact,approved=False):
        if approved is not True:
            raise PermissionError("Individual SEC request approval required.")
        cik=cik_id(cik)
        agent=contact_header(contact)
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET",f"/submissions/CIK{cik}.json",headers={"User-Agent":agent,"Accept":"application/json"})
            response=connection.getresponse()
            if response.status!=200:
                raise RuntimeError(f"SEC submissions unavailable (HTTP {response.status}).")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise ValueError("SEC response exceeded size limit.")
            return parse_filings(json.loads(raw),cik)
        finally:
            connection.close()
