"""Explicitly approved local test execution. Not a security sandbox."""
from dataclasses import dataclass
from pathlib import Path
from threading import Thread,Event
import os,re,subprocess,time
import psutil
from .file_management import _regular_path

OUTPUT_LIMIT=128*1024

@dataclass(frozen=True)
class TestResult:
    __test__=False  # Result data, not a pytest test class.
    status:str
    exit_code:int|None
    elapsed_seconds:float
    output:str
    cleanup_uncertain:bool=False

def plan_tests(root,interpreter,framework):
    root=_regular_path(root,True)
    tests=_regular_path(root/"tests",True)
    if not tests.is_relative_to(root):raise ValueError("Tests must belong to selected project")
    candidate=Path(interpreter)
    if not candidate.is_absolute():raise ValueError("Choose an absolute trusted Python executable")
    python=_regular_path(candidate.resolve(strict=True))
    if os.name=="nt" and python.name.casefold() not in ("python.exe","python3.exe"):
        raise ValueError("Choose a trusted Python executable, not a script or command.")
    if framework=="unittest":
        args=["-I","-B","-m","unittest","discover","-s",str(tests)]
    elif framework=="pytest":
        args=["-I","-B","-m","pytest","-q","-p","no:cacheprovider",str(tests)]
    else:raise ValueError("Unsupported test framework")
    return root,[str(python),*args]

def reduced_environment():
    sensitive=("TOKEN","SECRET","PASSWORD","PASSWD","API_KEY","APIKEY","PRIVATE_KEY","CREDENTIAL")
    blocked=("GIT_","GITHUB_","AWS_","AZURE_","OPENAI_","ANTHROPIC_","PYTHON","SSH_")
    return {k:v for k,v in os.environ.items() if not k.upper().startswith(blocked) and not any(word in k.upper() for word in sensitive)}

def _stop_child_tree(child,parent):
    """Only clean up the approved test process and its known descendants."""
    uncertain=False
    try:
        descendants=parent.children(recursive=True) if child.poll() is None and parent is not None and parent.is_running() else []
        for proc in reversed(descendants):
            try:proc.kill()
            except psutil.NoSuchProcess:pass
            except psutil.AccessDenied:uncertain=True
    except psutil.NoSuchProcess:pass
    except (psutil.AccessDenied,psutil.Error):uncertain=True
    if child.poll() is None:
        try:child.kill()
        except OSError:uncertain=True
    try:child.wait(timeout=5)
    except subprocess.TimeoutExpired:uncertain=True
    return uncertain

def run_tests(root,interpreter,framework,approved=False,timeout=60):
    if approved is not True:raise PermissionError("Explicit approval to execute trusted project tests required")
    if type(timeout) is not int or not 1<=timeout<=120:raise ValueError("Invalid test timeout")
    root,args=plan_tests(root,interpreter,framework)
    started=time.monotonic()
    proc=subprocess.Popen(args,cwd=str(root),env=reduced_environment(),shell=False,
                          stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
    try:tracked=psutil.Process(proc.pid) if proc.poll() is None else None
    except (psutil.NoSuchProcess,psutil.AccessDenied):tracked=None
    chunks=[];length=0;overflow=Event()
    def drain():
        nonlocal length
        with proc.stdout as stream:
            while chunk:=stream.read1(4096):
                room=max(0,OUTPUT_LIMIT-length)
                if room:chunks.append(chunk[:room]);length+=min(room,len(chunk))
                if len(chunk)>room:overflow.set()
    reader=Thread(target=drain,daemon=True)
    reader.start()
    status="completed";uncertain=False
    while proc.poll() is None:
        if overflow.is_set():
            status="output_limit";uncertain=_stop_child_tree(proc,tracked);break
        if time.monotonic()-started>=timeout:
            status="timed_out";uncertain=_stop_child_tree(proc,tracked);break
        time.sleep(.05)
    reader.join(timeout=2)
    if reader.is_alive():
        # An independently running descendant may have inherited stdout.
        uncertain=True
    if overflow.is_set() and status=="completed":status="output_limit"
    if status=="completed" and proc.returncode!=0:status="failed"
    output=b"".join(chunks).decode("utf-8",errors="replace")
    if framework=="pytest" and status=="failed" and proc.returncode==5:status="no_tests"
    if framework=="unittest" and status in ("completed","failed") and proc.returncode in (0,5) and re.search(r"(?m)^Ran 0 tests in [0-9.]+s\r?$",output):status="no_tests"
    if overflow.is_set():output+="\n[Output truncated at 128 KiB.]"
    return TestResult(status,proc.returncode,time.monotonic()-started,output,uncertain)
