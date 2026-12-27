"""Bounded static report for an explicitly selected local project."""
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from .coding import inventory,read_source,python_analysis

MAX_PYTHON_FILES=100
MAX_BYTES=2*1024*1024

@dataclass(frozen=True)
class ProjectAnalysis:
    available_files:int
    by_language:tuple
    python_reviewed:int
    python_omitted:int
    syntax_issues:tuple
    unreadable:int
    bytes_reviewed:int

def analyze_project(root):
    files=inventory(root)
    languages=Counter(file.language for file in files)
    python_files=[file for file in files if file.language=="Python"]
    count=omitted=unreadable=used=0
    issues=[]
    for file in python_files:
        if count+unreadable>=MAX_PYTHON_FILES or file.size>256*1024 or used+file.size>MAX_BYTES:
            omitted+=1
            continue
        try:
            source=read_source(root,file.relative_path)
            size=len(source.encode("utf-8"))
            if used+size>MAX_BYTES:
                omitted+=1
                continue
            used+=size
            report=python_analysis(source)
        except (OSError,ValueError,UnicodeError):
            unreadable+=1
            continue
        count+=1
        if not report.startswith("Python syntax check passed"):
            issues.append((file.relative_path,report))
    return ProjectAnalysis(len(files),tuple(sorted(languages.items())),count,omitted,tuple(issues),unreadable,used)

def format_analysis(report):
    lines=[
        "Read-only project overview",
        f"Eligible files: {report.available_files} (inventory cap 1,500; scan cap 25,000 paths).",
        "Language counts:",
        *(f"  {language}: {count}" for language,count in report.by_language),
        "",
        f"Python files statically reviewed: {report.python_reviewed}",
        f"Python files omitted by limits: {report.python_omitted}; unavailable: {report.unreadable}",
        f"Source bytes reviewed: {report.bytes_reviewed:,} (cap 2 MiB / 100 eligible Python files).",
        f"Syntax or analysis issues: {len(report.syntax_issues)}",
        *(f"  {path}: {issue}" for path,issue in report.syntax_issues),
        "",
        "No code executed. Syntax checks are not correctness or security checks. Other languages are counted, not parsed.",
    ]
    return "\n".join(lines)


def memory_summary(report, captured_at):
    """Minimal statistics for an explicitly named encrypted project memory."""
    from datetime import timezone
    if captured_at.tzinfo is None or captured_at.utcoffset() is None:
        raise ValueError("Snapshot time must include a timezone.")
    lines = [
        "Saved bounded static project snapshot (not live; not a security/correctness assessment).",
        f"Captured UTC: {captured_at.astimezone(timezone.utc).isoformat()}",
        f"Eligible source files: {report.available_files} (bounded inventory)",
        "Language counts: " + ", ".join(f"{language}: {count}" for language,count in report.by_language),
        f"Python files reviewed: {report.python_reviewed}; omitted: {report.python_omitted}; unreadable: {report.unreadable}",
        f"Syntax or static analysis issue count: {len(report.syntax_issues)}",
        "No project path, filenames, source, dependency details or issue messages included. No code executed.",
    ]
    return "\n".join(lines)
