import httpx
from conftest import API, H, login, uid


def test_multi_user_select(tenants):
    d = login("multi@studionouvelle.it", "Multi2026!")
    assert d["next"] == "scegli-cliente"
    assert {t["slug"] for t in d["tenants"]} >= {"atelier-demo", "atelier-signore"}
    s = httpx.post(f"{API}/auth/select-tenant", headers=H(d["token"]), json={"tenant_id": tenants["atelier-signore"]["id"]})
    assert s.status_code == 200, s.text
    tok = s.json()["token"]
    assert httpx.get(f"{API}/contacts", headers=H(tok)).status_code == 403  # operatore in Signore
    s2 = httpx.post(f"{API}/auth/select-tenant", headers=H(d["token"]), json={"tenant_id": tenants["atelier-demo"]["id"]})
    assert httpx.get(f"{API}/contacts", headers=H(s2.json()["token"])).status_code == 200


def test_no_membership(sa):
    slug = f"tscheck-nomem-{uid()}"
    tid = httpx.post(f"{API}/platform/tenants", headers=H(sa), json={"nome": f"TEST {slug}", "slug": slug}).json()["id"]
    em = f"tscheck-{uid()}@example.com"
    m = httpx.post(f"{API}/platform/tenants/{tid}/members", headers=H(sa),
                   json={"name": "tscheck nm", "email": em, "password": "Tscheck2026!", "role": "admin"}).json()
    uidv = m.get("id") or m.get("user", {}).get("id")
    p = httpx.patch(f"{API}/platform/tenants/{tid}/members/{uidv}", headers=H(sa), json={"attivo": False})
    assert p.status_code == 200, p.text
    r = httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"})
    assert r.status_code == 403 and ("Nessun cliente associato al tuo account" in r.text or "Utente disattivato" in r.text), r.text
    httpx.post(f"{API}/platform/tenants/{tid}/sospendi", headers=H(sa))
