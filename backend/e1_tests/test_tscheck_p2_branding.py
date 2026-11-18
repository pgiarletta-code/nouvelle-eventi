import httpx
from conftest import B
def test_settings(A):
    s=httpx.get(f"{B}/settings",headers=A); assert s.status_code==200
    p=httpx.get(f"{B}/public/settings"); assert p.status_code==200, p.text
    j=p.json(); assert any("logo" in k for k in j), j
    assert "privacy_text" in j or any("privacy" in k for k in j), j
def test_operator_forbidden(O):
    assert httpx.put(f"{B}/settings",json={},headers=O).status_code==403
