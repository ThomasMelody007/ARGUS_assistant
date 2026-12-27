"""Bounded World Bank Pink Sheet monthly historical-price workbook preview."""
from dataclasses import dataclass
from datetime import date,datetime,timezone
from decimal import Decimal,InvalidOperation
from io import BytesIO
import http.client
import math
import re
import zipfile

HOST="thedocs.worldbank.org"
PATH="/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx"
SOURCE="https://"+HOST+PATH
ATTRIBUTION="World Bank: Commodity Markets (Pink Sheet), monthly historical prices · https://www.worldbank.org/en/research/commodity-markets"
LIMIT=4*1024*1024
# Match exact provider column labels and units, not a positional spreadsheet assumption.
SERIES={
    "Crude oil, Brent":("$/bbl","USD per barrel"),
    "Crude oil, WTI":("$/bbl","USD per barrel"),
    "Coal, Australian":("$/mt","USD per metric tonne"),
    "Natural gas, Europe":("$/mmbtu","USD per million BTU"),
    "Natural gas, US":("$/mmbtu","USD per million BTU"),
    "Copper":("$/mt","USD per metric tonne"),
    "Gold":("$/troy oz","USD per troy ounce"),
    "Silver":("$/troy oz","USD per troy ounce"),
}


@dataclass(frozen=True)
class PriceMonth:
    period:str
    value:Decimal


@dataclass(frozen=True)
class CommoditySeries:
    name:str
    unit:str
    prices:tuple[PriceMonth,...]
    missing:int

    def change(self,months):
        if months not in (1,12):raise ValueError("Compare one or twelve months")
        if not self.prices:return None
        latest=self.prices[-1]
        year,month=map(int,latest.period.split("-"))
        prior=year*12+month-1-months
        earlier=f"{prior//12:04d}-{prior%12+1:02d}"
        old=next((row.value for row in self.prices if row.period==earlier),None)
        if old is None or old<=0:return None
        return (latest.value/old-1)*100


@dataclass(frozen=True)
class CommodityPreview:
    series:tuple[CommoditySeries,...]
    retrieved_at:str


def _normal(value):
    return " ".join(value.strip().casefold().split()) if isinstance(value,str) else ""


def _period(value):
    if isinstance(value,(date,datetime)):return value.strftime("%Y-%m")
    if isinstance(value,str):
        match=re.fullmatch(r"([0-9]{4})(?:M|-)(0[1-9]|1[0-2])",value.strip())
        if match:return match[1]+"-"+match[2]
    return None


def parse_workbook(payload,now=None):
    from openpyxl import load_workbook
    now=now or datetime.now(timezone.utc)
    if not isinstance(payload,bytes) or len(payload)>LIMIT:raise ValueError("Workbook exceeds response limit")
    with zipfile.ZipFile(BytesIO(payload)) as archive:
        members=archive.infolist()
        if len(members)>1000 or sum(member.file_size for member in members)>32*1024*1024:
            raise ValueError("Workbook expanded size exceeds limit")
        if any(row.filename.startswith(("xl/externalLinks/","xl/vbaProject")) for row in members):
            raise ValueError("Unexpected linked or macro-enabled workbook")
    book=load_workbook(BytesIO(payload),read_only=True,data_only=True,keep_links=False)
    try:
        if "Monthly Prices" not in book.sheetnames:raise ValueError("Expected World Bank Monthly Prices worksheet")
        sheet=book["Monthly Prices"]
        if sheet.max_row and sheet.max_row>2000 or sheet.max_column and sheet.max_column>250:
            raise ValueError("Unexpected workbook dimensions")
        rows=list(sheet.iter_rows(min_row=1,max_row=min(sheet.max_row or 2000,2000),
                                 max_col=min(sheet.max_column or 250,250),values_only=True))
        header_index=None
        columns={}
        mapping={_normal(name):name for name in SERIES}
        for index,row in enumerate(rows[:10]):
            found={}
            for col,value in enumerate(row):
                name=mapping.get(_normal(value))
                if not name:continue
                if name in found:raise ValueError("Duplicate recognised commodity header")
                found[name]=col
            if found:
                if header_index is not None:raise ValueError("Ambiguous commodity columns")
                header_index=index
                columns=found
        if header_index is None or header_index+1>=len(rows):raise ValueError("Missing commodity headings")
        valid={}
        for name,index in columns.items():
            unit=_normal(rows[header_index+1][index]).strip("()")
            if unit==SERIES[name][0]:valid[name]=index
        if not valid:raise ValueError("Unknown commodity units")
        cutoff=(now.year*12+now.month-1)-24
        first=f"{cutoff//12:04d}-{cutoff%12+1:02d}"
        current=now.strftime("%Y-%m")
        entries={}
        for row in rows[header_index+2:]:
            period=_period(row[0])
            if period is None or not first<=period<current:continue
            if period in entries:raise ValueError("Duplicate historical price month")
            entries[period]=row
        if not entries:raise ValueError("No recent published periods")
        results=[]
        for name,index in valid.items():
            prices=[]
            for period,row in sorted(entries.items()):
                value=row[index]
                if type(value) not in (int,float) or not math.isfinite(value):continue
                try:price=Decimal(str(value))
                except InvalidOperation:continue
                if not Decimal(0)<price<=Decimal("1000000"):continue
                prices.append(PriceMonth(period,price))
            if prices:results.append(CommoditySeries(name,SERIES[name][1],tuple(prices),24-len(prices)))
        if not results:raise ValueError("Recognised columns contain no valid prices")
        return CommodityPreview(tuple(sorted(results,key=lambda row:row.name)),now.isoformat())
    finally:
        book.close()


class CommodityClient:
    def fetch(self,*,approved=False):
        if approved is not True:raise PermissionError("Explicit World Bank request approval required")
        connection=http.client.HTTPSConnection(HOST,timeout=25)
        try:
            connection.request("GET",PATH,headers={"Accept":"application/vnd.openxmlformats-officedocument.spreadsheetml.sheet","User-Agent":"ARGUS-Assistant"})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"World Bank workbook unavailable (HTTP {response.status})")
            raw=response.read(LIMIT+1)
            return parse_workbook(raw)
        finally:
            connection.close()
