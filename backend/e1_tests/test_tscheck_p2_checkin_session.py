import httpx
from datetime import datetime, timedelta
from conftest import B, event, checkin
from p2 import sess, new_inv, pub, R
def test_wrong_session_and_force(A,O):
    now=datetime.now(R); e=event(A,maxp=10,data_inizio=(now-timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M"),data_fine=(now+timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M"))
    cur=sess(A,e["id"],"Ora",now-timedelta(minutes=60),hours=1.9)
    fut=sess(A,e["id"],"Dopo",now-timedelta(hours=6),hours=1)
    _,i=new_inv(A,e["id"]); r=pub(i["token"],"confirm",json={"accompagnatori":0,"session_id":fut["id"]}); assert r.status_code==200,r.text
    code=r.json().get("alt_code") or i["alt_code"]
    r=checkin(O,e["id"],code).json(); assert r["esito"]=="sessione_errata", r
    r=httpx.post(f"{B}/checkin",json={"event_id":e["id"],"valore":code,"metodo":"codice","forza":True},headers=O).json()
    assert r["esito"]=="valido" and r.get("autorizzato_manualmente") and r.get("fuori_fascia"), r
    a=httpx.get(f"{B}/invitations/{i['id']}",headers=A).json(); assert a["checkin_autorizzato_manualmente"]
