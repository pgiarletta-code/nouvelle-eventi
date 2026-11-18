import httpx
from conftest import B, contact, event, invite
def test_history_note_mancata(A,O):
    e=event(A); c=contact(A); _,inv=invite(A,e["id"],[c["id"]]); i=inv[0]
    httpx.post(f"{B}/invitations/send-email",json={"invitation_ids":[i["id"]]},headers=A)
    r=httpx.patch(f"{B}/invitations/{i['id']}/note",json={"note_operatore":"tscheck nota"},headers=A); assert r.status_code==200
    h=httpx.get(f"{B}/contacts/{c['id']}/events",headers=A).json()[0]
    assert h["evento"]==e["nome"] and h["canale"]=="email" and h["data_invio"] and h["note_operatore"]=="tscheck nota"
    httpx.patch(f"{B}/events/{e['id']}/stato",json={"stato":"evento_concluso"},headers=A)
    h=httpx.get(f"{B}/contacts/{c['id']}/events",headers=A).json()[0]; assert h["mancata_partecipazione"] is True
