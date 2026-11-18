import httpx
from conftest import B
from p3 import p3event, confirmed, ci
SFI="6afde91723f6b0289f7a7d08"
def test_seed_report(A):
    c=httpx.get(f"{B}/events/{SFI}/report",headers=A).json()["counters"]
    exp=dict(invitati=8,confermati=3,entrati=2,mancata_partecipazione=2,fuori_lista=1,annullati=1,presenti=2,tasso_partecipazione=33.3)
    assert {k:c[k] for k in exp}==exp,c
def test_live_after_checkin(A,O):
    e=p3event(A); c,inv,_=confirmed(A,e["id"]); b=httpx.get(f"{B}/events/{e['id']}/live",headers=A).json()["entrati"]
    ci(O,e["id"],inv["id"]); l=httpx.get(f"{B}/events/{e['id']}/live",headers=A).json()
    assert l["entrati"]==b+1 and l["ultimi_arrivi"][0]["nome"].startswith(c["nome"]),l
    assert c["email"] not in str(l) and "telefono" not in str(l)
    assert httpx.get(f"{B}/events/{e['id']}/live",headers=O).status_code==403
