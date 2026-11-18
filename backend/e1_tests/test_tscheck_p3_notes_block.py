import httpx
from conftest import B
from p3 import p3event, confirmed, ci
def test_note_anomaly_block(A,O):
    e=p3event(A); c,inv,code=confirmed(A,e["id"])
    r=httpx.post(f"{B}/checkin/note",json={"invitation_id":inv["id"],"testo":"tscheck-nota-xyz"},headers=O); assert r.status_code in(200,201),r.text
    assert "tscheck-nota-xyz" in httpx.get(f"{B}/contacts/{c['id']}/events",headers=A).text
    r=httpx.post(f"{B}/checkin/anomalie",json={"event_id":e["id"],"invitation_id":inv["id"],"tipo":"altro","testo":"tscheck-anom"},headers=O); assert r.status_code in(200,201),r.text
    an=httpx.get(f"{B}/events/{e['id']}/anomalie",headers=A).text; assert "tscheck-anom" in an,an[:300]
    c2,inv2,code2=confirmed(A,e["id"])
    assert httpx.post(f"{B}/invitations/{inv2['id']}/blocca",json={"motivo":"tscheck"},headers=A).status_code==200
    r=httpx.post(f"{B}/checkin",json={"event_id":e["id"],"valore":code2,"metodo":"codice"},headers=O).json()
    assert "non autorizzato" in str(r).lower(),r
