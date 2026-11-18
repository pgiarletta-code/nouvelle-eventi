import uuid, httpx, pytest
B="http://localhost:8001/api"
def login(e,p):
    r=httpx.post(f"{B}/auth/login",json={"email":e,"password":p}); assert r.status_code==200,r.text; return {"Authorization":"Bearer "+r.json()["token"]}
@pytest.fixture(scope="session")
def A(): return login("admin@ateliersignore.it","Atelier2026!")
@pytest.fixture(scope="session")
def O(): return login("ingresso@ateliersignore.it","Ingresso2026!")
def sfx(): return uuid.uuid4().hex[:6]
def contact(A,email=True,phone=True,**kw):
    s=sfx(); d={"nome":f"tscheck-{s}","cognome":"Test",**kw}
    if email: d["email"]=f"delivered+ts{s}@resend.dev"
    if phone: d["telefono"]="+39333"+str(uuid.uuid4().int)[:7]
    r=httpx.post(f"{B}/contacts",json=d,headers=A); assert r.status_code in(200,201),r.text; return r.json()
def event(A,maxp=50,**kw):
    d={"nome":f"tscheck-ev-{sfx()}","sede":"Salerno","data_inizio":"2027-05-01T18:00","data_fine":"2027-05-01T22:00","max_partecipanti":maxp,**kw}
    r=httpx.post(f"{B}/events",json=d,headers=A); assert r.status_code in(200,201),r.text; return r.json()
def invite(A,eid,cids):
    r=httpx.post(f"{B}/events/{eid}/invitations",json={"contact_ids":cids},headers=A); assert r.status_code in(200,201),r.text
    return r.json(), httpx.get(f"{B}/events/{eid}/invitations",headers=A).json()
def checkin(H,eid,v): return httpx.post(f"{B}/checkin",json={"event_id":eid,"valore":v,"metodo":"codice"},headers=H)
