"""Metadata freshness signals, never a verdict on source reliability."""
from datetime import datetime,timezone

def review_sources(passages,max_age_days=365,now=None):
    if type(max_age_days) is not int or not 1<=max_age_days<=3650:
        raise ValueError("Choose a review threshold from 1 to 3650 days.")
    now=now or datetime.now(timezone.utc)
    if now.utcoffset() is None:raise ValueError("Timezone-aware review time required.")
    unique={}
    for passage in passages:
        metadata=(passage.modified_at,passage.extracted_at,passage.sha256)
        unique.setdefault(passage.source,set()).add(metadata)
    lines=[f"Local source metadata review · threshold {max_age_days} days",
           "File modification time is not publication date. Recent metadata does not prove truth, originality or reliability. Verify author, publication date and corroborating sources independently.",""]
    for source,metadata in unique.items():
        lines.append(source)
        if len(metadata)!=1:
            lines.append("  Conflicting metadata; inspect original file(s).")
            continue
        modified,extracted,digest=next(iter(metadata))
        if digest:lines.append(f"  SHA-256 of extracted input: {digest} (not proof of authenticity)")
        try:
            m=datetime.fromisoformat(modified)
            e=datetime.fromisoformat(extracted)
            if m.utcoffset() is None or e.utcoffset() is None:raise ValueError()
        except (ValueError,TypeError):
            lines.append("  Unavailable or invalid timestamps; freshness unknown.")
            continue
        age=(now-m).total_seconds()/86400
        lines.append(f"  Modified (UTC): {m.astimezone(timezone.utc).isoformat()}")
        lines.append(f"  Extracted (UTC): {e.astimezone(timezone.utc).isoformat()}")
        if m>now or e>now or m>e:
            lines.append("  Inconsistent or future timestamps; inspect source.")
        elif age>max_age_days:
            lines.append(f"  File metadata older than threshold ({int(age)} days); review for outdated information.")
        else:
            lines.append(f"  File metadata within threshold ({int(age)} days); content freshness remains unknown.")
    if not unique:lines.append("No extracted documents to review.")
    return "\n".join(lines)
