"""Read-only source inventory in an explicitly selected project."""
from pathlib import Path
from dataclasses import dataclass
import os, ast

LANGUAGES = {".py":"Python", ".js":"JavaScript", ".ts":"TypeScript", ".tsx":"TypeScript",
             ".jsx":"JavaScript", ".cs":"C#", ".cpp":"C++", ".c":"C", ".h":"C/C++",
             ".rs":"Rust", ".go":"Go", ".java":"Java", ".html":"HTML", ".css":"CSS",
             ".md":"Markdown", ".toml":"TOML", ".yaml":"YAML", ".yml":"YAML", ".sql":"SQL"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build", ".idea", ".ssh", ".aws", "secrets"}
SENSITIVE_NAMES = ("secret", "credential", "password", "private_key", "token", "api_key", "apikey", ".env")

@dataclass(frozen=True)
class SourceFile:
    relative_path: str
    language: str
    size: int

def safe_name(path):
    return path.suffix.casefold() in LANGUAGES and not any(word in path.name.casefold() for word in SENSITIVE_NAMES)

def inventory(root, limit=1500, scan_limit=25000):
    root = Path(root).resolve(strict=True)
    if not root.is_dir() or type(limit) is not int or not 1<=limit<=1500 or type(scan_limit) is not int or not 1<=scan_limit<=50000:
        raise ValueError("Select a project directory")
    result = []
    scanned = 0
    for base, directories, files in os.walk(root, followlinks=False):
        kept=[]
        for d in sorted(directories):
            scanned+=1
            if scanned>scan_limit:return result
            candidate=Path(base)/d
            if d.casefold() not in SKIP_DIRS and not d.startswith(".") and not candidate.is_symlink() and not getattr(candidate,"is_junction",lambda:False)() and candidate.resolve().is_relative_to(root):
                kept.append(d)
        directories[:]=kept
        for name in sorted(files):
            scanned+=1
            if scanned>scan_limit:return result
            path = Path(base)/name
            try:
                if not safe_name(path) or path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
                    continue
                result.append(SourceFile(str(path.relative_to(root)), LANGUAGES[path.suffix.casefold()], path.stat().st_size))
                if len(result) >= limit:
                    return result
            except OSError:
                continue
    return result

def read_source(root, relative_path):
    root = Path(root).resolve(strict=True)
    candidate = root / relative_path
    path = candidate.resolve(strict=True)
    if not path.is_relative_to(root) or not safe_name(path) or not path.is_file() or path.stat().st_size > 256 * 1024:
        raise ValueError("Source file is unavailable or outside the permitted project")
    relative = candidate.relative_to(root)
    if any(part.startswith(".") or part.casefold() in SKIP_DIRS for part in relative.parts[:-1]):
        raise ValueError("Source path is excluded")
    if any((root.joinpath(*relative.parts[:i])).is_symlink() or getattr(root.joinpath(*relative.parts[:i]),"is_junction",lambda:False)() for i in range(1,len(relative.parts)+1)):
        raise ValueError("Symbolic links are excluded")
    return path.read_text(encoding="utf-8", errors="replace")


def python_analysis(source):
    """Static syntax and structure only; compilation does not execute the code."""
    if not isinstance(source,str) or len(source.encode("utf-8"))>256*1024:
        raise ValueError("Source exceeds analysis limit")
    try:
        tree=ast.parse(source,filename="<selected source>",mode="exec")
        compile(tree,"<selected source>","exec",dont_inherit=True)
    except SyntaxError as exc:
        return f"Python syntax check failed · line {exc.lineno or '?'} · column {exc.offset or '?'}: {exc.msg}"
    except (ValueError,RecursionError,MemoryError):
        return "Python syntax check unavailable: invalid or overly complex source."
    nodes=list(ast.walk(tree))
    functions=sum(isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) for n in nodes)
    classes=sum(isinstance(n,ast.ClassDef) for n in nodes)
    imports=sum(isinstance(n,(ast.Import,ast.ImportFrom)) for n in nodes)
    return (f"Python syntax check passed · {len(source.splitlines())} lines · "
            f"{functions} function(s) · {classes} class(es) · {imports} import statement(s). "
            "Static only: no code executed, tests run or claims about correctness.")
