"""Read-only Git status for explicitly selected ordinary local repositories."""
from pathlib import Path
import os,shutil,subprocess

def _read_git(root,approved,args):
    if approved is not True:
        raise PermissionError("Git inspection requires explicit action")
    root=Path(root).resolve(strict=True)
    metadata=root/".git"
    if not metadata.is_dir() or metadata.is_symlink() or not metadata.resolve().is_relative_to(root):
        raise ValueError("Select an ordinary local repository root")
    git=shutil.which("git")
    if not git:
        raise RuntimeError("Git is not installed")
    env={key:value for key,value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1",GIT_CONFIG_GLOBAL=os.devnull,GIT_TERMINAL_PROMPT="0",GIT_OPTIONAL_LOCKS="0",
               GIT_NO_LAZY_FETCH="1",GIT_NO_REPLACE_OBJECTS="1",GIT_ALLOW_PROTOCOL="")
    result=subprocess.run([git,"--no-pager","-c","core.fsmonitor=false","-c","core.untrackedCache=false",
                           "-C",str(root),*args],
                          capture_output=True,timeout=8,check=True,env=env,
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
    if len(result.stdout)>250000:
        raise ValueError("Git output exceeded preview limit")
    return result.stdout.decode("utf-8",errors="replace")


def git_status(root,approved=False):
    return _read_git(root,approved,["status","--porcelain=v1","--branch","--untracked-files=no","--ignore-submodules=all"]) or "No tracked changes reported."


def git_history(root,approved=False):
    """Read a small local HEAD history with no diffs, notes, signatures or remotes."""
    return _read_git(root,approved,["log","--max-count=30","--no-notes","--no-show-signature",
                                    "--no-ext-diff","--no-textconv","--format=%h %cs %s","HEAD","--"])
