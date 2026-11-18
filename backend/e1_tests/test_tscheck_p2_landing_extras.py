import httpx
from datetime import datetime
from conftest import B, event
from p2 import new_inv, pub, sess
def test_extras(A):
    e=event(A); s=sess(A,e["id"],"X",datetime(2027,5,1,18,30))
    c,i=new_inv(A,e["id"]); assert pub(i["token"],"confirm",json={"accompagnatori":0,"session_id":s["id"]}).status_code==200
    ics=httpx.get(f"{B}/public/invitations/{i['token']}/calendar.ics").text
    assert "BEGIN:VCALENDAR" in ics and ("T163000Z" in ics or "Europe/Rome:20270501T183000" in ics), ics[:600]
    r=pub(i["token"],"assistenza",json={"messaggio":"tscheck aiuto"}); assert r.status_code in(200,201),r.text
    from p2 import inv_of; a=inv_of(A,e["id"],c["id"]); assert a["richieste_assistenza"] and a["assistenza_aperte"]>=1
    r=pub(i["token"],"dati",json={"telefono":"+39 347 1234567"}); assert r.status_code==200,r.text
    cc=httpx.get(f"{B}/contacts/{c['id']}",headers=A).json(); assert "3471234567" in cc["telefono"].replace(" ","") and cc.get("modifiche"), cc
