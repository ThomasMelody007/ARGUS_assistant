import sys
import uuid
import pytest
from argus_assistant.security import Request, Risk, authorize, Credentials, Action, ActionGate
from argus_assistant.tasks import BackgroundTasks

def test_sensitive_denied_by_default():
    for risk in (Risk.SENSITIVE, Risk.EXTERNAL):
        assert not authorize(Request("example", risk))
        assert authorize(Request("example", risk), True)
    assert authorize(Request("read", Risk.READ_LOCAL))
    assert not authorize(Request("read", "unknown"), True)

class FakeVault:
    def __init__(self):
        self.data = {}
    def set_password(self, s, n, v):
        self.data[s,n] = v
    def get_password(self, s, n):
        return self.data.get((s,n))
    def delete_password(self, s, n):
        self.data.pop((s,n))

def test_credentials_delegate_to_vault():
    c = Credentials(FakeVault())
    c.store("test", "secret")
    assert c.get("test") == "secret"
    c.delete("test")
    assert c.get("test") is None

@pytest.mark.skipif(sys.platform != "win32", reason="Windows Credential Manager required")
def test_windows_vault_roundtrip():
    c = Credentials()
    name = "ci-test-" + uuid.uuid4().hex
    try:
        c.store(name, "temporary-ci-test-value")
        assert c.get(name) == "temporary-ci-test-value"
    finally:
        if c.get(name) is not None:
            c.delete(name)
    assert c.get(name) is None

def test_gate_uses_registered_risk():
    calls = []
    g = ActionGate({"write": Action(Risk.SENSITIVE, calls.append)})
    with pytest.raises(PermissionError):
        g.run("write", args=("x",))
    with pytest.raises(PermissionError):
        g.run("unknown", approved=True)
    assert not calls
    g.run("write", approved=True, args=("x",))
    assert calls == ["x"]

def test_background_result():
    tasks = BackgroundTasks()
    try:
        assert tasks.submit(sum, [1,2]).result(timeout=3) == 3
    finally:
        tasks.close()
