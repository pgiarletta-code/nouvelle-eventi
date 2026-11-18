import httpx
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from conftest import B, contact, event, invite, sfx
R=ZoneInfo("Europe/Rome")
def sess(A,eid,nome,start,hours=2,cap=None):
    d={"nome":nome,"data":start.strftime("%Y-%m-%d"),"ora_inizio":start.strftime("%H:%M"),"ora_fine":(start+timedelta(hours=hours)).strftime("%H:%M"),"capienza":cap}
    r=httpx.post(f"{B}/events/{eid}/sessions",json=d,headers=A); assert r.status_code in(200,201),r.text; j=r.json()
    return [s for s in j if s["nome"]==nome][0] if isinstance(j,list) else j
def inv_of(A,eid,cid):
    return [i for i in httpx.get(f"{B}/events/{eid}/invitations",headers=A).json() if i["contact_id"]==cid][0]
def new_inv(A,eid,**kw):
    c=contact(A,**kw); invite(A,eid,[c["id"]]); return c,inv_of(A,eid,c["id"])
def pub(t,path="",**kw): return httpx.post(f"{B}/public/invitations/{t}/{path}",**kw) if path else httpx.get(f"{B}/public/invitations/{t}")
