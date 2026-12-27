"""Bounded local declarative workflow catalogue, no executable or remote extensions."""
import json
from .automation import Skill,Workflow,parse_skill,encode_skill
from .storage import database,get_setting

KEY="saved_skill_catalogue"
BUILTINS=(
    Skill("Daily system check","System monitoring"),
    Workflow("Stored intelligence review",("Cached global intelligence","Defensive cyber catalog")),
    Workflow("Full local overview",("System monitoring","Cached global intelligence","Defensive cyber catalog")),
)


def decode_catalogue(raw):
    data=json.loads(raw)
    if not isinstance(data,list) or len(data)>50 or any(not isinstance(row,str) for row in data):raise ValueError("Invalid local catalogue.")
    skills=[parse_skill(row) for row in data]
    if len({s.name.casefold() for s in skills})!=len(skills):raise ValueError("Duplicate catalogue name.")
    return skills


class SkillCatalogue:
    def __init__(self,path):self.path=path

    def list(self):
        return decode_catalogue(get_setting(self.path,KEY,"[]"))

    def save(self,skill,replace=False):
        # Validate type and encoding through the same strict manifest parser.
        skill=parse_skill(encode_skill(skill))
        with database(self.path) as db:
            row=db.execute("SELECT value FROM settings WHERE key=?",(KEY,)).fetchone()
            existing=decode_catalogue(row[0] if row else "[]")
            same=[i for i,s in enumerate(existing) if s.name.casefold()==skill.name.casefold()]
            if same and replace is not True:raise ValueError("A saved workflow already has this name.")
            if same:existing[same[0]]=skill
            else:
                if len(existing)>=50:raise ValueError("Local catalogue limit is 50.")
                existing.append(skill)
            db.execute("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(KEY,json.dumps([encode_skill(s) for s in existing])))

    def remove(self,name,approved=False):
        if approved is not True:raise PermissionError("Approve removing the saved manifest.")
        with database(self.path) as db:
            row=db.execute("SELECT value FROM settings WHERE key=?",(KEY,)).fetchone()
            existing=decode_catalogue(row[0] if row else "[]")
            kept=[s for s in existing if s.name.casefold()!=name.casefold()]
            db.execute("INSERT INTO settings VALUES (?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",(KEY,json.dumps([encode_skill(s) for s in kept])))
            return len(existing)!=len(kept)
