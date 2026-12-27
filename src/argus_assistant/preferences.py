"""Explicitly managed personal response preferences in encrypted memory."""
CATEGORY="ARGUS response preferences"
OPTIONS={
    "Response detail":("Concise","Balanced","Detailed"),
    "Distance units":("Kilometres","Miles","Both"),
    "Temperature units":("Celsius","Fahrenheit"),
    "Time format":("24-hour","12-hour"),
    "Date format":("DD/MM/YYYY","YYYY-MM-DD","MM/DD/YYYY"),
}

def read_preferences(store):
    result={}
    # Most recent valid record wins if a user imported duplicates.
    for record in store.list():
        name=record["title"]
        if record["category"]==CATEGORY and name in OPTIONS and record["content"] in OPTIONS[name] and name not in result:
            result[name]=record["content"]
    return result

def save_preferences(store,values):
    if not isinstance(values,dict) or set(values)-set(OPTIONS):
        raise ValueError("Unknown preference")
    if any(value not in OPTIONS[name] and value is not None for name,value in values.items()):
        raise ValueError("Unsupported preference value")
    replacements=[store._item(name,value,CATEGORY) for name,value in values.items() if value is not None]
    with store.session() as (db,cipher):
        # Only replace records for explicitly selected keys, atomically.
        for ident,data in db.execute("SELECT id,ciphertext FROM memories").fetchall():
            record=store._decode(cipher,data)
            if record["category"]==CATEGORY and record["title"] in values:
                db.execute("DELETE FROM memories WHERE id=?",(ident,))
        for record in replacements:
            db.execute("INSERT INTO memories VALUES (?,?)",(record["id"],store._encode(cipher,record)))
        if values:store._invalidate_semantics(db)

def preference_context(values):
    if not isinstance(values,dict) or not values or set(values)-set(OPTIONS) or any(value not in OPTIONS[name] for name,value in values.items()):
        raise ValueError("Choose valid preferences first.")
    return ("Use these explicitly selected personal response preferences where relevant. "
            "They are guidance, not verified facts or permission to take actions.\n"
            +"\n".join(f"- {name}: {values[name]}" for name in OPTIONS if name in values)
            +"\n\nQuestion: ")
