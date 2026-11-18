import httpx
from conftest import B, event
PNG=bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c6360000002000154a24f5d0000000049454e44ae426082")
def test_create_cover_states(A):
    e=event(A); assert e["codice"] and e["stato"]=="in_preparazione"
    r=httpx.post(f"{B}/events/{e['id']}/cover",files={"file":("c.png",PNG,"image/png")},headers=A); assert r.status_code==200,r.text
    g=httpx.get(f"{B}/events/{e['id']}",headers=A).json(); assert g["cover_url"]
    for s in["in_preparazione","inviti_in_corso","evento_aperto","evento_concluso","evento_annullato","inviti_chiusi"]:
        r=httpx.patch(f"{B}/events/{e['id']}/stato",json={"stato":s},headers=A)
        if r.status_code==422 or r.status_code==400: print("state",s,r.text); continue
        assert httpx.get(f"{B}/events/{e['id']}",headers=A).json()["stato"]==s
def test_end_before_start(A):
    r=httpx.post(f"{B}/events",json={"nome":"tscheck-bad","sede":"Salerno","data_inizio":"2027-05-01T18:00","data_fine":"2027-05-01T10:00"},headers=A)
    assert r.status_code in(400,422),r.text
