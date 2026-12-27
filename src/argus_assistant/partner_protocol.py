"""Authenticated, loopback-only aggregate snapshot protocol and reference adapter."""
from datetime import datetime,timezone
from hashlib import sha256
import hmac
import http.client
import json
import re
import secrets
from http.server import BaseHTTPRequestHandler,HTTPServer
from .integrations import PRODUCTS,Snapshot,clean_metrics,_timestamp,AUTHENTICATED_MODE

PATH="/v1/snapshot"
LIMIT=64*1024


def secret_key(value):
    if not isinstance(value,str) or not re.fullmatch(r"[0-9a-fA-F]{64}",value):
        raise ValueError("Enter a 64-hex-character shared protocol key.")
    return bytes.fromhex(value)


def signature(key,domain,nonce,body=b""):
    return hmac.new(key,domain+b"\n"+nonce.encode("ascii")+b"\n"+body,sha256).hexdigest()


def encode_snapshot(application,timestamp,metrics):
    cleaned=clean_metrics(application,metrics)
    if not cleaned:raise ValueError("No supported metrics.")
    return json.dumps({"schema":"argus.snapshot.v1","application":application,
                       "timestamp":_timestamp(timestamp),"metrics":cleaned},
                      separators=(",",":"),allow_nan=False).encode()


def parse_snapshot(body,application,now=None):
    if application not in PRODUCTS:raise ValueError("Unsupported partner.")
    data=json.loads(body)
    if not isinstance(data,dict) or data.get("schema")!="argus.snapshot.v1" or data.get("application")!=application:
        raise ValueError("Unexpected partner identity or protocol.")
    metrics=clean_metrics(application,data.get("metrics"))
    if not metrics:raise ValueError("No valid partner metrics.")
    now=now or datetime.now(timezone.utc)
    return Snapshot(application,_timestamp(data.get("timestamp")),metrics,AUTHENTICATED_MODE,now.isoformat())


class PartnerClient:
    def fetch(self,port,application,key,approved=False):
        if approved is not True:raise PermissionError("Individual partner lookup approval required.")
        if type(port) is not int or not 1024<=port<=65535 or application not in PRODUCTS:
            raise ValueError("Choose a supported partner and local port 1024–65535.")
        key=secret_key(key)
        nonce=secrets.token_hex(24)
        connection=http.client.HTTPConnection("127.0.0.1",port=port,timeout=5)
        try:
            connection.request("GET",PATH,headers={"X-Argus-Nonce":nonce,"X-Argus-Request":signature(key,b"request-v1",nonce)})
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError("Partner rejected request or unavailable.")
            body=response.read(LIMIT+1)
            if len(body)>LIMIT:raise ValueError("Partner response exceeded limit.")
            supplied=response.getheader("X-Argus-Response","")
            expected=signature(key,b"response-v1",nonce,body)
            if not re.fullmatch(r"[0-9a-f]{64}",supplied) or not hmac.compare_digest(supplied,expected):
                raise ValueError("Partner response authentication failed.")
            return parse_snapshot(body,application)
        finally:
            connection.close()


def reference_server(port,application,key,source):
    """Bind a single-machine, explicitly started read-only reference adapter.

    source() returns (timestamp, metrics). No code is imported from peers and
    no request path can modify the source. Never bind this adapter publicly.
    """
    if type(port) is not int or not 0<=port<=65535 or application not in PRODUCTS:
        raise ValueError("Invalid reference adapter configuration.")
    key=secret_key(key)
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()
        def log_message(self,*args):pass
        def do_GET(self):
            nonce=self.headers.get("X-Argus-Nonce","")
            supplied=self.headers.get("X-Argus-Request","")
            if self.path!=PATH or not re.fullmatch(r"[0-9a-f]{48}",nonce) or not re.fullmatch(r"[0-9a-f]{64}",supplied) or not hmac.compare_digest(supplied,signature(key,b"request-v1",nonce)):
                self.send_error(403)
                return
            try:
                timestamp,metrics=source()
                body=encode_snapshot(application,timestamp,metrics)
            except Exception:
                self.send_error(503)
                return
            if len(body)>LIMIT:
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header("Content-Type","application/json")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("X-Argus-Response",signature(key,b"response-v1",nonce,body))
            self.end_headers()
            self.wfile.write(body)
    return HTTPServer(("127.0.0.1",port),Handler)
