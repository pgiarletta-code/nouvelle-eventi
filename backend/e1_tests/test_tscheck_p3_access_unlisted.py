import httpx
from conftest import B, contact
from p3 import p3event, confirmed, ci, acc_login
def test_access_point_recorded(A,O):
    e=p3event(A); c,inv,_=confirmed(A,e["id"])
    r=ci(O,e["id"],inv["id"],punto="Ingresso B"); assert r.status_code==200 and r.json()["esito"]=="valido",r.text
    h=httpx.get(f"{B}/contacts/{c['id']}/events",headers=A).text; assert "Ingresso B" in h,h[:500]
def test_unlisted_match_and_new(A):
    H=acc_login(); e=p3event(A); c=contact(A)
    r=httpx.post(f"{B}/checkin/fuori-lista",json={"event_id":e["id"],"nome":c["nome"],"cognome":"Test","email":c["email"],"punto_accesso":"Ingresso A"},headers=H)
    assert r.status_code in(200,201),r.text
    invs=httpx.get(f"{B}/events/{e['id']}/invitations",headers=A).json()
    m=[i for i in invs if i["contact_id"]==c["id"]]; assert m and m[0]["stato"]=="entrato" and m[0].get("fuori_lista"),m
    import uuid; em=f"tscheck-new-{uuid.uuid4().hex[:6]}@example.com"
    r=httpx.post(f"{B}/checkin/fuori-lista",json={"event_id":e["id"],"nome":"tscheck-new","cognome":"Z","email":em},headers=H); assert r.status_code in(200,201),r.text
    cs=httpx.get(f"{B}/contacts",params={"q":em},headers=A).json(); cs=cs if isinstance(cs,list) else cs.get("items",[])
    n=[x for x in cs if x.get("email")==em]; assert n and "manual" in str(n[0].get("fonte","")).lower(),n
