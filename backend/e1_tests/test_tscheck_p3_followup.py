import httpx
from conftest import B
from p3 import p3event, confirmed
def test_followups(A,O):
    e=p3event(A); c1,_,_=confirmed(A,e["id"]); c2,_,_=confirmed(A,e["id"])
    r=httpx.post(f"{B}/events/{e['id']}/followup",json={"segmento":"mancata_partecipazione","tipo":"chiamata"},headers=A); assert r.status_code in(200,201),r.text
    fs=httpx.get(f"{B}/followups",params={"event_id":e["id"],"stato":"da_contattare"},headers=A).json(); fs=fs if isinstance(fs,list) else fs.get("items",[])
    ids={f["contact_id"] for f in fs}; assert {c1["id"],c2["id"]}<=ids and len(fs)==2,fs
    httpx.post(f"{B}/events/{e['id']}/followup",json={"segmento":"mancata_partecipazione"},headers=A)
    fs2=httpx.get(f"{B}/followups",params={"event_id":e["id"]},headers=A).json(); fs2=fs2 if isinstance(fs2,list) else fs2.get("items",[])
    assert len(fs2)==2,("duplicate follow-ups",len(fs2))
    r=httpx.patch(f"{B}/followups/{fs[0]['id']}",json={"stato":"fatto","esito":"tscheck ok"},headers=A); assert r.status_code==200
    d=httpx.get(f"{B}/followups",params={"event_id":e["id"],"stato":"fatto"},headers=A).json(); d=d if isinstance(d,list) else d.get("items",[])
    assert len(d)==1
    r=httpx.post(f"{B}/followups",json={"contact_id":c1["id"],"event_id":e["id"],"tipo":"appuntamento","nota":"tscheck-manual"},headers=A); assert r.status_code in(200,201),r.text
    assert "tscheck-manual" in httpx.get(f"{B}/contacts/{c1['id']}/events",headers=A).text
    assert httpx.get(f"{B}/followups",headers=O).status_code==403
