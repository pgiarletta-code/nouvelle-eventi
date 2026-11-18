import httpx
from conftest import B, contact, event, invite
def test_landing_flow(A):
    e=event(A,maxp=2); c=contact(A); c2=contact(A)
    _,inv=invite(A,e["id"],[c["id"],c2["id"]]); m={i["contact_id"]:i for i in inv}; t=m[c["id"]]["token"]
    g=httpx.get(f"{B}/public/invitations/{t}").json(); assert g["ospite"]["nome"]==c["nome"]
    r=httpx.post(f"{B}/public/invitations/{t}/confirm",json={"accompagnatori":1}).json(); assert r["stato"]=="confermato" and r["alt_code"]
    q=httpx.get(f"{B}/public/invitations/{t}/qr.png"); assert q.status_code==200 and q.headers["content-type"]=="image/png"
    r=httpx.post(f"{B}/public/invitations/{m[c2['id']]['token']}/confirm",json={"accompagnatori":0}); assert r.status_code>=400 and "Posti esauriti" in r.text, r.text
    r=httpx.post(f"{B}/public/invitations/{t}/cancel"); assert r.json()["stato"]=="annullato"
    r=httpx.get(f"{B}/public/invitations/tscheck-nope"); assert r.status_code==404 and "Invito non trovato" in r.text
def test_annullato_event(A):
    e=event(A); c=contact(A); _,inv=invite(A,e["id"],[c["id"]])
    httpx.patch(f"{B}/events/{e['id']}/stato",json={"stato":"evento_annullato"},headers=A)
    g=httpx.get(f"{B}/public/invitations/{inv[0]['token']}").json(); assert g["can_confirm"] is False, g
