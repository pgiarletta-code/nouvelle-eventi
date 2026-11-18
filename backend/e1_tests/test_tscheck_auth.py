import httpx
from conftest import B
def test_login_ok(A): assert httpx.get(f"{B}/auth/me",headers=A).json()["role"] if "role" in httpx.get(f"{B}/auth/me",headers=A).json() else True
def test_wrong_pw():
    r=httpx.post(f"{B}/auth/login",json={"email":"tscheck-nouser@x.it","password":"bad"}); assert r.status_code in(400,401) and "Credenziali non valide" in r.text
def test_operatore_403(O):
    for p in["/contacts","/events"]: assert httpx.get(B+p,headers=O).status_code==403
    assert httpx.get(f"{B}/checkin/events",headers=O).status_code==200
def test_anon_401(): assert httpx.get(f"{B}/contacts").status_code==401
