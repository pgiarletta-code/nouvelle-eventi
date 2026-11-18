import httpx
from conftest import B, contact, event, invite, sfx, login
def acc_login(): return login("accoglienza@ateliersignore.it","Accoglienza2026!")
def p3event(A,checkout=True,punti=("Ingresso A","Ingresso B")):
    e=event(A); r=httpx.put(f"{B}/events/{e['id']}/accesso",json={"punti_accesso":list(punti),"checkout_attivo":checkout},headers=A); assert r.status_code==200,r.text
    httpx.patch(f"{B}/events/{e['id']}/stato",json={"stato":"evento_aperto"},headers=A); return e
def confirmed(A,eid):
    c=contact(A); invite(A,eid,[c["id"]])
    inv=[i for i in httpx.get(f"{B}/events/{eid}/invitations",headers=A).json() if i["contact_id"]==c["id"]][0]
    r=httpx.post(f"{B}/public/invitations/{inv['token']}/confirm",json={"accompagnatori":0}); assert r.status_code==200,r.text
    return c,inv,r.json()["alt_code"]
def ci(H,eid,iid,mod="ingresso",punto=None,**kw):
    return httpx.post(f"{B}/checkin",json={"event_id":eid,"invitation_id":iid,"metodo":"manuale","modalita":mod,"punto_accesso":punto,**kw},headers=H)
