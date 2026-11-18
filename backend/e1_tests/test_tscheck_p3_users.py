import httpx
from conftest import B, sfx, login
def test_create_operator_and_permission(A,O):
    s=sfx(); em=f"tscheck-op-{s}@example.com"
    r=httpx.post(f"{B}/users",json={"name":f"tscheck-op-{s}","email":em,"password":"Tscheck2026!","role":"operatore","puo_fuori_lista":False},headers=A)
    assert r.status_code in(200,201),r.text
    H=login(em,"Tscheck2026!")
    me=httpx.get(f"{B}/auth/me",headers=H).json(); assert me.get("puo_fuori_lista") in (False,None),me
    ev=httpx.get(f"{B}/checkin/events",headers=H); assert ev.status_code==200
    eid=ev.json()[0]["id"] if isinstance(ev.json(),list) else None
    r=httpx.post(f"{B}/checkin/fuori-lista",json={"event_id":eid,"nome":"tscheck-x","cognome":"y"},headers=H); assert r.status_code==403,r.text
    r=httpx.post(f"{B}/checkin/fuori-lista",json={"event_id":eid,"nome":"tscheck-x","cognome":"y"},headers=O); assert r.status_code==403,r.text
    assert httpx.get(f"{B}/users",headers=H).status_code==403
