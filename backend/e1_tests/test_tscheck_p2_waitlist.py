import httpx, concurrent.futures as cf
from datetime import datetime
from conftest import B, event
from p2 import new_inv, pub, sess
def test_waitlist_flow(A):
    e=event(A,maxp=10); s=sess(A,e["id"],"W",datetime(2027,5,1,18),cap=1)
    _,a=new_inv(A,e["id"]); assert pub(a["token"],"confirm",json={"accompagnatori":0,"session_id":s["id"]}).status_code==200
    _,b=new_inv(A,e["id"]); _,c=new_inv(A,e["id"])
    for x in (b,c): r=pub(x["token"],"waitlist",json={"accompagnatori":0,"session_id":s["id"]}); assert r.status_code in(200,201),r.text
    wl=httpx.get(f"{B}/events/{e['id']}/waitlist",headers=A).json(); print(wl)
    assert pub(a["token"],"cancel").status_code==200
    bi=httpx.get(f"{B}/invitations/{b['id']}",headers=A).json(); assert bi["offerta_scadenza"], bi["stato"]
    r=httpx.post(f"{B}/invitations/{b['id']}/simula-scadenza-offerta",headers=A); assert r.status_code==200,r.text
    ci=httpx.get(f"{B}/invitations/{c['id']}",headers=A).json(); assert ci["offerta_scadenza"], ci["stato"]
def test_parallel_one_seat(A):
    e=event(A,maxp=1); invs=[new_inv(A,e["id"])[1] for _ in range(5)]
    with cf.ThreadPoolExecutor(5) as x: res=list(x.map(lambda i:pub(i["token"],"confirm",json={"accompagnatori":0}).status_code,invs))
    assert res.count(200)==1, res
