"""Explicit read-only public or authorized GitHub repository metadata lookup."""
from dataclasses import dataclass
from datetime import datetime,timezone
import http.client,json,re
from urllib.parse import urlsplit

HOST="api.github.com"
LIMIT=512*1024

@dataclass(frozen=True)
class RepositorySnapshot:
    full_name:str
    branch:str
    stars:int
    forks:int
    open_items:int
    archived:bool
    pushed_at:str|None
    retrieved_at:str
    private:bool=False

def repository_name(value):
    if not isinstance(value,str) or len(value)>250:raise ValueError("Enter public owner/repository or GitHub URL.")
    value=value.strip()
    if "://" in value:
        parts=urlsplit(value)
        if parts.scheme!="https" or parts.netloc.casefold()!="github.com" or parts.query or parts.fragment:
            raise ValueError("Use a direct public github.com repository URL.")
        value=parts.path.strip("/")
    if value.endswith(".git"):value=value[:-4]
    if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?/[A-Za-z0-9_.-]{1,100}",value):
        raise ValueError("Use a valid owner/repository name.")
    if value.split("/")[1] in (".",".."):raise ValueError("Invalid repository name.")
    return value

def parse_repository(data,expected,now=None,allow_private=False):
    if not isinstance(data,dict) or type(data.get("private")) is not bool or (data["private"] and not allow_private):
        raise ValueError("Repository visibility is unavailable or not approved.")
    full=data.get("full_name")
    if not isinstance(full,str) or repository_name(full).casefold()!=expected.casefold():
        raise ValueError("Unexpected repository identity.")
    branch=data.get("default_branch")
    if not isinstance(branch,str) or not 1<=len(branch)<=200 or any(ord(c)<32 for c in branch):raise ValueError("Invalid default branch.")
    counts=[]
    for key in ("stargazers_count","forks_count","open_issues_count"):
        value=data.get(key)
        if type(value) is not int or value<0:raise ValueError("Invalid repository count.")
        counts.append(value)
    archived=data.get("archived")
    if type(archived) is not bool:raise ValueError("Invalid archive status.")
    pushed=data.get("pushed_at")
    if pushed is not None:
        at=datetime.fromisoformat(pushed.replace("Z","+00:00"))
        if at.utcoffset() is None:raise ValueError("Missing push timezone.")
        pushed=at.astimezone(timezone.utc).isoformat()
    now=now or datetime.now(timezone.utc)
    return RepositorySnapshot(full,branch,*counts,archived,pushed,now.isoformat(),data["private"])

class PublicGitHubClient:
    allow_private=False

    def headers(self):
        return {"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2026-03-10","User-Agent":"ARGUS-Assistant"}

    def fetch(self,value,approved=False):
        if approved is not True:raise PermissionError("Explicit public GitHub lookup approval required.")
        name=repository_name(value)
        connection=http.client.HTTPSConnection(HOST,timeout=15)
        try:
            connection.request("GET","/repos/"+name,headers=self.headers())
            response=connection.getresponse()
            if response.status!=200:raise RuntimeError(f"GitHub repository lookup unavailable (HTTP {response.status}).")
            raw=response.read(LIMIT+1)
            if len(raw)>LIMIT:raise RuntimeError("GitHub response exceeded preview limit.")
            return parse_repository(json.loads(raw),name,allow_private=self.allow_private)
        finally:
            connection.close()

class AuthorizedGitHubClient(PublicGitHubClient):
    """Fine-grained PAT supplied by the user, never sent anywhere but api.github.com."""
    allow_private=True

    def __init__(self,token):
        if not isinstance(token,str) or not re.fullmatch(r"github_pat_[A-Za-z0-9_]{20,240}",token):
            raise ValueError("Enter a fine-grained GitHub personal access token.")
        self._token=token

    def headers(self):
        return {**super().headers(),"Authorization":"Bearer "+self._token}
