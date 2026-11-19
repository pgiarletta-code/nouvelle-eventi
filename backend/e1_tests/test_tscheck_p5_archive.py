import httpx
from conftest import API, H, uid


def test_archive_restore(sa, tenants):
    slug = f"tscheck-arch-{uid()}"
    t = httpx.post(f"{API}/platform/tenants", headers=H(sa), json={"nome": slug, "slug": slug, "sender_name": slug})
    assert t.status_code in (200, 201), t.text
    tid = t.json()["id"]
    em = f"{slug}@example.com"
    m = httpx.post(f"{API}/platform/tenants/{tid}/members", headers=H(sa), json={"name": "tscheck", "email": em, "password": "Tscheck2026!", "role": "admin"})
    assert m.status_code in (200, 201), m.text
    assert httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"}).status_code == 200
    a = httpx.post(f"{API}/platform/tenants/{tid}/archivia", headers=H(sa))
    assert a.status_code == 200, a.text
    ids = [x["id"] for x in httpx.get(f"{API}/platform/tenants", headers=H(sa)).json()]
    assert tid not in ids
    ids = [x["id"] for x in httpx.get(f"{API}/platform/tenants", headers=H(sa), params={"archiviati": True}).json()]
    assert tid in ids
    lg = httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"})
    assert lg.status_code >= 400, lg.text
    pub = httpx.get(f"{API}/public/settings", headers={"X-Tenant-Slug": slug})
    assert pub.status_code >= 400 or "non disponibile" in pub.text.lower(), pub.text[:200]
    assert httpx.post(f"{API}/platform/tenants/{tid}/ripristina", headers=H(sa)).status_code == 200
    assert httpx.post(f"{API}/auth/login", json={"email": em, "password": "Tscheck2026!"}).status_code == 200
    assert httpx.post(f"{API}/platform/tenants/{tid}/archivia", headers=H(sa)).status_code == 200  # leave archived


def test_signore_cannot_be_archived(sa, tenants):
    r = httpx.post(f"{API}/platform/tenants/{tenants['atelier-signore']['id']}/archivia", headers=H(sa))
    assert r.status_code >= 400, r.text
