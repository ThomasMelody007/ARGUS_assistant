"""Optional manually authorised TrueLayer Data v3 balance preview. GET only."""
from dataclasses import dataclass
from datetime import datetime,timezone
from decimal import Decimal
import http.client,json,re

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


class BankBalanceClient:
    def fetch(self,environment,token,connection_id,account_id,*,approved=False):
        if approved is not True:raise PermissionError("Explicit read-only bank request approval required")
        if environment not in HOSTS:raise ValueError("Unknown banking environment")
        token,connection_id,account_id=_token(token),_identifier(connection_id),_identifier(account_id)
        conn=http.client.HTTPSConnection(HOSTS[environment],timeout=15)
        try:
            conn.request("GET",f"/v3/connected-accounts/{account_id}/balance",
                         headers={"Authorization":"Bearer "+token,"Connection-Id":connection_id,
                                  "Accept":"application/json","User-Agent":"ARGUS-Assistant"})
            resp=conn.getresponse()
            if resp.status!=200:
                if resp.status in (401,403):raise BankUnavailable("Authorisation expired, missing or revoked.")
                if resp.status==429:raise BankUnavailable("Provider request limit reached. Try again later.")
                raise BankUnavailable("Banking provider returned an unavailable balance.")
            raw=resp.read(256*1024+1)
            if len(raw)>256*1024:raise ValueError("Response too large")
            return parse_balance(json.loads(raw),environment)
        except (ValueError,TypeError,KeyError,OSError,http.client.HTTPException) as exc:
            raise BankUnavailable("Banking response unavailable, malformed or unsupported.") from exc
        finally:conn.close()
