"""Optional manually authorised TrueLayer Data v3 read-only account and request previews."""
from dataclasses import dataclass
from datetime import date,datetime,timezone
from decimal import Decimal
import http.client,json,re
from uuid import UUID

HOSTS={"sandbox":"api.truelayer-sandbox.com","production":"api.truelayer.com"}
CURRENCIES=frozenset(("GBP","EUR","USD","AUD"))


class BankUnavailable(RuntimeError):pass


@dataclass(frozen=True)
class BankBalance:
    environment:str
    currency:str
    current:Decimal
    available:Decimal|None
    overdraft:Decimal|None
    retrieved_at:str


def _identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,200}",value):
        raise ValueError("Invalid connection/account identifier")
    return value


def _token(value):
    if not isinstance(value,str) or not 10<=len(value)<=8192 or not re.fullmatch(r"[A-Za-z0-9._~+/=-]+",value):
        raise ValueError("Invalid bearer token")
    return value


def parse_balance(data,environment,now=None):
    if not isinstance(data,dict) or data.get("currency") not in CURRENCIES or environment not in HOSTS:
        raise ValueError("Unsupported balance currency or format")
    def amount(key,required=False):
        val=data.get(key)
        if val is None and not required:return None
        if type(val) is not int or abs(val)>10**15:raise ValueError("Invalid minor-unit amount")
        return Decimal(val)/100
    return BankBalance(environment,data["currency"],amount("current_balance_in_minor",True),
                       amount("available_balance_in_minor"),amount("overdraft_in_minor"),
                       (now or datetime.now(timezone.utc)).isoformat())


@dataclass(frozen=True)
class ConnectedAccount:
    ident:str
    account_type:str
    customer_segment:str
    currency:str


@dataclass(frozen=True)
class AccountPreview:
    environment:str
    accounts:tuple[ConnectedAccount,...]
    potentially_incomplete:bool
    retrieved_at:str


def parse_accounts(data,environment,now=None):
    if environment not in HOSTS or not isinstance(data,dict) or not isinstance(data.get("items"),list) or len(data["items"])>50:
        raise ValueError("Invalid connected account response")
    results=[]
    seen=set()
    for item in data["items"]:
        if not isinstance(item,dict):raise ValueError("Invalid account resource")
        ident=_identifier(item.get("id"))
        if ident in seen or item.get("account_type") not in ("current","savings") or item.get("customer_segment") not in ("retail","business") or item.get("currency") not in ("GBP","EUR"):
            raise ValueError("Invalid or unsupported connected account")
        seen.add(ident)
        # Deliberately discard names, account numbers, sort codes, IBAN and BIC.
        results.append(ConnectedAccount(ident,item["account_type"],item["customer_segment"],item["currency"]))
    pagination=data.get("pagination")
    if pagination is not None and not isinstance(pagination,dict):
        raise ValueError("Invalid account pagination")
    cursor=(pagination or {}).get("next_cursor")
    if cursor is not None and not isinstance(cursor,str):raise ValueError("Invalid account cursor")
    return AccountPreview(environment,tuple(results),bool(cursor) or len(results)==50,
                          (now or datetime.now(timezone.utc)).isoformat())


def _request(environment,token,connection_id,path,parser,*,approved,body=None):
    if approved is not True:raise PermissionError("Explicit read-only bank request approval required")
    if environment not in HOSTS:raise ValueError("Unknown banking environment")
    token,connection_id=_token(token),_identifier(connection_id)
    conn=http.client.HTTPSConnection(HOSTS[environment],timeout=15)
    try:
        headers={"Authorization":"Bearer "+token,"Connection-Id":connection_id,
                 "Accept":"application/json","User-Agent":"ARGUS-Assistant"}
        if body is None:
            conn.request("GET",path,headers=headers)
        else:
            headers["Content-Type"]="application/json"
            conn.request("POST",path,body=json.dumps(body).encode(),headers=headers)
        resp=conn.getresponse()
        if resp.status!=(200 if body is None else 202):
            if resp.status in (401,403):raise BankUnavailable("Authorisation expired, missing or revoked.")
            if resp.status==429:raise BankUnavailable("Provider request limit reached. Try again later.")
            raise BankUnavailable("Banking provider returned unavailable data.")
        raw=resp.read(256*1024+1)
        if len(raw)>256*1024:raise ValueError("Response too large")
        return parser(json.loads(raw),environment)
    except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
        raise BankUnavailable("Banking response unavailable, malformed or unsupported.") from exc
    finally:conn.close()


class BankBalanceClient:
    def fetch(self,environment,token,connection_id,account_id,*,approved=False):
        if approved is not True:raise PermissionError("Explicit read-only bank request approval required")
        account_id=_identifier(account_id)
        return _request(environment,token,connection_id,f"/v3/connected-accounts/{account_id}/balance",
                        parse_balance,approved=approved)

    def accounts(self,environment,token,connection_id,*,approved=False):
        return _request(environment,token,connection_id,"/v3/connected-accounts?type=account",
                        parse_accounts,approved=approved)


@dataclass(frozen=True)
class TransactionRequestStatus:
    environment: str
    ident: str
    status: str
    retrieved_at: str


def _request_id(value):
    if not isinstance(value,str) or len(value)!=36:
        raise ValueError("Invalid transaction request ID")
    canonical=str(UUID(value))
    if value.lower()!=canonical:
        raise ValueError("Invalid transaction request ID")
    return canonical


def _date_range(start,end):
    if not isinstance(start,str) or not isinstance(end,str):
        raise ValueError("Dates must be YYYY-MM-DD")
    first,last=date.fromisoformat(start),date.fromisoformat(end)
    if (first.isoformat()!=start or last.isoformat()!=end or first>last
            or (last-first).days>90 or last>datetime.now(timezone.utc).date()):
        raise ValueError("Select an inclusive historical range of at most 91 days")
    return start,end


def parse_transaction_request(data,environment,*,expected_id=None,initial=False):
    if environment not in HOSTS or not isinstance(data,dict):
        raise ValueError("Invalid request status")
    ident=_request_id(data.get("id") if initial else data.get("id",expected_id))
    if expected_id is not None and ident!=expected_id:
        raise ValueError("Unexpected transaction request ID")
    status=data.get("status")
    if status not in (("pending",) if initial else ("pending","completed","failed")):
        raise ValueError("Unknown transaction request status")
    if status=="completed" and data.get("result") is None:
        raise ValueError("Missing completed result")
    # The published reference confirms the state envelope but not monetary
    # item fields. Discard all result data rather than guessing sign/units.
    return TransactionRequestStatus(environment,ident,status,datetime.now(timezone.utc).isoformat())


class BankTransactionRequestClient:
    """Manual request and status only; never a payment endpoint or auto poll."""
    def create(self,environment,token,connection_id,account_id,start,end,*,approved=False):
        if approved is not True:raise PermissionError("Explicit transaction data request approval required")
        account_id=_identifier(account_id)
        start,end=_date_range(start,end)
        return _request(environment,token,connection_id,
                        f"/v3/connected-accounts/{account_id}/transactions/requests",
                        lambda data,env:parse_transaction_request(data,env,initial=True),
                        approved=True,body={"from":start,"to":end,"page_size":50})

    def status(self,environment,token,connection_id,account_id,request_id,*,approved=False):
        if approved is not True:raise PermissionError("Explicit transaction status request approval required")
        account_id,request_id=_identifier(account_id),_request_id(request_id)
        return _request(environment,token,connection_id,
                        f"/v3/connected-accounts/{account_id}/transactions/requests/{request_id}",
                        lambda data,env:parse_transaction_request(data,env,expected_id=request_id),
                        approved=True)
