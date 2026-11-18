import httpx
from conftest import B, contact, event, invite
def test_invite_send_wa(A):
    e=event(A); c1=contact(A); c2=contact(A,email=False); c3=contact(A,phone=False)
    r,inv=invite(A,e["id"],[c1["id"],c2["id"],c3["id"]]); assert r["creati"]==3 and all(i["stato"]=="da_inviare" for i in inv)
    r,_=invite(A,e["id"],[c1["id"]]); assert r["esclusi"]==1 and "già invitat" in (r["esclusi_message"]+r["message"])
    m={i["contact_id"]:i for i in inv}
    s=httpx.post(f"{B}/invitations/send-email",json={"invitation_ids":[m[c1["id"]]["id"],m[c2["id"]]["id"]]},headers=A); assert s.status_code==200,s.text
    inv=httpx.get(f"{B}/events/{e['id']}/invitations",headers=A).json(); m={i["contact_id"]:i for i in inv}
    assert m[c1["id"]]["stato"]=="inviato" and m[c1["id"]]["canale"]=="email", m[c1["id"]]
    assert m[c2["id"]]["stato_invio"]=="errore" or m[c2["id"]]["stato"]=="errore", m[c2["id"]]
    w=m[c1["id"]]["whatsapp_url"]; assert w.startswith("https://wa.me/"+c1["telefono_norm"]) and "/invito/"+m[c1["id"]]["token"] in w
    assert not m[c3["id"]]["whatsapp_url"]
