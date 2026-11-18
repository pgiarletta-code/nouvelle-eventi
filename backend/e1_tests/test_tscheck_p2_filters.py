import httpx
from conftest import B, event, contact, sfx
def test_filters_cluster_preview(A):
    e=event(A); camp=f"tscheck-camp-{sfx()}"
    c1=contact(A,provincia="SA",campagna_meta=camp,fascia_valore="premium",consenso_newsletter=True)
    c2=contact(A,provincia="NA",campagna_meta=camp,fascia_valore="bassa")
    r=httpx.get(f"{B}/events/{e['id']}/candidates",params={"campagna_meta":camp,"provincia":"SA"},headers=A).json()
    assert [x["id"] for x in r]==[c1["id"]], r
    r=httpx.get(f"{B}/events/{e['id']}/candidates",params={"campagna_meta":camp,"fascia_valore":"bassa"},headers=A).json(); assert [x["id"] for x in r]==[c2["id"]]
    cl=httpx.post(f"{B}/clusters",json={"nome":f"tscheck-cl-{sfx()}","filtri":{"campagna_meta":camp}},headers=A); assert cl.status_code in(200,201),cl.text
    assert any(x.get("id")==cl.json().get("id") for x in httpx.get(f"{B}/clusters",headers=A).json())
    p=httpx.post(f"{B}/events/{e['id']}/invitations/preview",json={"contact_ids":[c1["id"],c2["id"]],"canale":"email"},headers=A).json()
    assert p["conteggi"]["totale"]==2 and p["conteggi"]["senza_consenso"]==1, p
    from p2 import sess; from datetime import datetime; s=sess(A,e["id"],"S",datetime(2027,5,1,18))
    r=httpx.post(f"{B}/events/{e['id']}/invitations",json={"contact_ids":[c1["id"],c2["id"]],"escludi_senza_consenso":True,"session_id":s["id"],"canale_preferito":"email"},headers=A).json()
    assert r["creati"]==1, r
    inv=httpx.get(f"{B}/events/{e['id']}/invitations",headers=A).json(); assert len(inv)==1 and inv[0]["session_id"]==s["id"] and inv[0]["canale_preferito"]=="email"
    p=httpx.post(f"{B}/events/{e['id']}/invitations/preview",json={"contact_ids":[c1["id"]]},headers=A).json(); assert p["conteggi"]["gia_invitati"]==1
