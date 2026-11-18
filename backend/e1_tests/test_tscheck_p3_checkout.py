import httpx
from conftest import B
from p3 import p3event, confirmed, ci
def test_checkout_flow(A,O):
    e=p3event(A); c,inv,_=confirmed(A,e["id"])
    st=lambda: httpx.get(f"{B}/checkin/events/{e['id']}/stats",headers=O).json()
    r=ci(O,e["id"],inv["id"],"uscita").json(); assert "nessun ingresso" in str(r).lower(),r
    assert ci(O,e["id"],inv["id"],punto="Ingresso A").json()["esito"]=="valido"
    p0=st().get("presenti"); r=ci(O,e["id"],inv["id"],"uscita").json(); assert "uscita registrata" in str(r).lower(),r
    assert st().get("presenti")==p0-1,(p0,st())
    r=ci(O,e["id"],inv["id"],"uscita").json(); assert "già registrata" in str(r).lower(),r
    r=ci(O,e["id"],inv["id"],punto="Ingresso A").json(); assert "ripetuto" in str(r).lower(),r
