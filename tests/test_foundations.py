from argus_assistant.security import Request, Risk, authorize, Credentials
from argus_assistant.tasks import BackgroundTasks

def test_sensitive_denied_by_default():
    for risk in (Risk.SENSITIVE, Risk.EXTERNAL):
        assert not authorize(Request("example", risk))
        assert authorize(Request("example", risk), True)
    assert authorize(Request("read", Risk.READ_LOCAL))

def test_credentials_delegate_to_keyring(monkeypatch):
    data = {}
    monkeypatch.setattr("keyring.set_password", lambda s,n,v: data.update({(s,n):v}))
    monkeypatch.setattr("keyring.get_password", lambda s,n: data.get((s,n)))
    monkeypatch.setattr("keyring.delete_password", lambda s,n: data.pop((s,n)))
    c = Credentials()
    c.store("test", "secret")
    assert c.get("test") == "secret"
    c.delete("test")
    assert c.get("test") is None

def test_background_result():
    tasks = BackgroundTasks()
    try:
        assert tasks.submit(sum, [1,2]).result(timeout=3) == 3
    finally:
        tasks.close()
