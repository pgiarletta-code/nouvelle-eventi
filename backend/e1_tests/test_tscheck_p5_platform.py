import httpx
from conftest import API, H, login, uid


def test_migration_zero_loss(sa):
    r = httpx.get(f"{API}/platform/migration", headers=H(sa))
    assert r.status_code == 200
    assert any(m.get("zero_loss") is True for m in r.json())


def test_signore_admin_lands_in_tenant():
    d = login("admin@ateliersignore.it", "Atelier2026!")
    assert d["next"] == "area"
    me = httpx.get(f"{API}/auth/me", headers=H(d["token"])).json()
    assert me["tenant"]["slug"] == "atelier-signore"


def test_tenants_list_counters(sa, tenants):
    assert {"atelier-signore", "atelier-demo"} <= set(tenants)
    assert "contatori" in tenants["atelier-demo"]


def test_tenant_admin_forbidden(demo):
    r = httpx.get(f"{API}/platform/tenants", headers=H(demo))
    assert r.status_code == 403


def test_create_dup_suspend_reactivate(sa):
    slug = f"tscheck-p5-{uid()}"
    r = httpx.post(f"{API}/platform/tenants", headers=H(sa), json={"nome": f"TEST {slug}", "slug": slug})
    assert r.status_code in (200, 201), r.text
    tid = r.json()["id"]
    r2 = httpx.post(f"{API}/platform/tenants", headers=H(sa), json={"nome": "dup", "slug": slug})
    assert r2.status_code in (400, 409, 422)
    assert "già in uso" in r2.text, r2.text
    em = f"tscheck-{uid()}@example.com"
    m = httpx.post(f"{API}/platform/tenants/{tid}/members", headers=H(sa),
                   json={"name": "tscheck user", "email": em, "password": "Tscheck2026!", "role": "admin"})
    assert m.status_code in (200, 201), m.text
    assert httpx.post(f"{API}/platform/tenants/{tid}/sospendi", headers=H(sa)).status_code == 200
    lr = httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"})
    assert lr.status_code in (401, 403) and "Cliente sospeso" in lr.text, lr.text
    p = httpx.get(f"{API}/public/settings", headers={"X-Tenant-Slug": slug})
    assert p.status_code in (403, 404) and "Pagina non disponibile" in p.text
    assert httpx.post(f"{API}/platform/tenants/{tid}/riattiva", headers=H(sa)).status_code == 200
    assert httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"}).status_code == 200
    # leave TEST tenant suspended per briefing cleanup
    httpx.post(f"{API}/platform/tenants/{tid}/sospendi", headers=H(sa))


def test_impersonation_audit(sa, tenants):
    tid = tenants["atelier-signore"]["id"]
    s = httpx.post(f"{API}/auth/select-tenant", headers=H(sa), json={"tenant_id": tid})
    assert s.status_code == 200, s.text
    tok = s.json()["token"]
    assert httpx.get(f"{API}/auth/me", headers=H(tok)).json().get("impersonating")
    nm = f"tscheck-imp-{uid()}"
    assert httpx.post(f"{API}/contacts", headers=H(tok), json={"nome": nm, "cognome": "x", "email": f"{nm}@example.com"}).status_code in (200, 201)
    a = httpx.get(f"{API}/platform/tenants/{tid}/audit", headers=H(sa))
    assert a.status_code == 200 and "Studio Nouvelle" in a.text, a.text[:300]
