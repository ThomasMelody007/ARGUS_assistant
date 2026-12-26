"""Read-only source inventory in an explicitly selected project."""
from pathlib import Path
from dataclasses import dataclass
import os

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

def inventory(root, limit=1500):
    root = Path(root).resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Select a project directory")
    result = []
    for base, directories, files in os.walk(root, followlinks=False):
        directories[:] = sorted(d for d in directories if d.casefold() not in SKIP_DIRS and not d.startswith(".") and not (Path(base)/d).is_symlink())
        for name in sorted(files):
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
    if any((root.joinpath(*relative.parts[:i])).is_symlink() for i in range(1,len(relative.parts)+1)):
        raise ValueError("Symbolic links are excluded")
    return path.read_text(encoding="utf-8", errors="replace")
