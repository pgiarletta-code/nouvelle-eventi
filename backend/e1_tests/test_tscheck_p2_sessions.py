import httpx
from datetime import datetime
from conftest import B, event
from p2 import sess, new_inv, pub
def test_validation(A):
    e=event(A); r=httpx.post(f"{B}/events/{e['id']}/sessions",json={"nome":"","data":"x","ora_inizio":"25:00","ora_fine":"10:00"},headers=A)
    assert r.status_code==422, r.text
def test_booking_full_modify(A):
    e=event(A,maxp=10); s1=sess(A,e["id"],"A",datetime(2027,5,1,18),cap=1); s2=sess(A,e["id"],"B",datetime(2027,5,1,20),cap=5)
    _,i=new_inv(A,e["id"]); assert pub(i["token"],"confirm",json={"accompagnatori":0}).status_code==422
    assert pub(i["token"],"confirm",json={"accompagnatori":0,"session_id":s1["id"]}).status_code==200
    _,j=new_inv(A,e["id"]); r=pub(j["token"],"confirm",json={"accompagnatori":0,"session_id":s1["id"]})
    assert r.status_code==409 and r.json()["detail"].get("waitlist"), r.text
    r=pub(i["token"],"confirm",json={"accompagnatori":2,"session_id":s2["id"]}); assert r.status_code==200, r.text
    a=httpx.get(f"{B}/invitations/{i['id']}",headers=A).json(); assert a["session_id"]==s2["id"] and a["accompagnatori"]==2
