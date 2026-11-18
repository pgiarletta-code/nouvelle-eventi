import httpx, concurrent.futures as cf
from conftest import B, contact, event, invite, checkin
def setup(A):
    e=event(A); c=contact(A); _,inv=invite(A,e["id"],[c["id"]]); t=inv[0]["token"]
    r=httpx.post(f"{B}/public/invitations/{t}/confirm",json={"accompagnatori":0}).json(); return e,c,r["alt_code"],t
def test_results(A,O):
    e,c,code,t=setup(A)
    r=checkin(O,e["id"],code).json(); assert r["esito"]=="valido" and r["messaggio"]=="Accesso autorizzato" and r["stats"]["entrati"]==1
    r=checkin(O,e["id"],code).json(); assert r["messaggio"]=="Invito già utilizzato" and r["entrato_at"]
    assert checkin(O,e["id"],"ZZQQ999").json()["messaggio"]=="Invito non valido"
    e2,_,code2,_=setup(A); assert "Evento diverso" in checkin(O,e["id"],code2).json()["messaggio"]
    e3,_,code3,t3=setup(A); httpx.post(f"{B}/public/invitations/{t3}/cancel")
    assert checkin(O,e3["id"],code3).json()["messaggio"]=="Invito annullato"
def test_search_and_manual(A,O):
    e,c,code,t=setup(A)
    l=httpx.get(f"{B}/checkin/events/{e['id']}/search",params={"q":c["nome"]},headers=O).json(); assert len(l)==1
    iid=l[0].get("id") or l[0].get("invitation_id")
    r=httpx.post(f"{B}/checkin",json={"event_id":e["id"],"invitation_id":iid,"metodo":"manuale"},headers=O).json(); assert r["esito"]=="valido",r
def test_concurrent(A,O):
    e,c,code,t=setup(A)
    with cf.ThreadPoolExecutor(8) as x: res=list(x.map(lambda _:checkin(O,e["id"],code).json()["esito"],range(8)))
    assert res.count("valido")==1, res
