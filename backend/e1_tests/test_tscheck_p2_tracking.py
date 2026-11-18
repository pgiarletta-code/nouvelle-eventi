import httpx
from conftest import B, event
from p2 import new_inv
def test_click_unsub_unavailable(A):
    e=event(A); c,i=new_inv(A,e["id"],consenso_newsletter=True)
    assert httpx.get(f"{B}/t/c/{i['token']}").status_code==302
    ts=httpx.get(f"{B}/invitations/{i['id']}",headers=A).json()["tracking_summary"]
    assert ts["click"]["conteggio"]==1 and ts["click"]["prima"], ts
    assert ts["bounce"]["disponibile"] is False and ts["consegna"]["disponibile"] is False and ts["reclamo"]["disponibile"] is False
    assert httpx.post(f"{B}/public/unsubscribe/{i['token']}").status_code==200
    assert httpx.get(f"{B}/contacts/{c['id']}",headers=A).json()["consenso_newsletter"] is False
def test_open_after_send(A):
    e=event(A); c,i=new_inv(A,e["id"])
    r=httpx.post(f"{B}/invitations/send-email",json={"invitation_ids":[i["id"]]},headers=A,timeout=60); assert r.status_code==200 and r.json()["inviati"]==1, r.text[:200]
    assert httpx.get(f"{B}/t/o/{i['token']}.gif").status_code==200
    ts=httpx.get(f"{B}/invitations/{i['id']}",headers=A).json()["tracking_summary"]; assert ts["apertura"]["conteggio"]>=1 and ts["apertura"]["prima"]
def test_reminder_idempotent(A):
    e=event(A); c,i=new_inv(A,e["id"]); httpx.post(f"{B}/public/invitations/{i['token']}/confirm",json={"accompagnatori":0})
    r1=httpx.post(f"{B}/events/{e['id']}/promemoria/invia",headers=A,timeout=60).json()
    r2=httpx.post(f"{B}/events/{e['id']}/promemoria/invia",headers=A,timeout=60).json()
    assert r1["inviati"]==1 and r2["inviati"]==0 and r2["gia_inviati"]==1, (r1,r2)
def test_reminder_disable(A):
    e=event(A); assert httpx.patch(f"{B}/events/{e['id']}/promemoria",json={"attivo":False},headers=A).json()["promemoria_attivo"] is False
