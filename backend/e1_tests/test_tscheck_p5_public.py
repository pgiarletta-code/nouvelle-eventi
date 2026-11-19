import httpx
from conftest import API, H, uid

TOK = "uCXEUtcBU6-oSkDRuKaP34f1_Rfcf0ye"


def test_resolve_and_wrong_slug():
    assert httpx.get(f"{API}/public/resolve/{TOK}").json()["slug"] == "atelier-signore"
    assert httpx.get(f"{API}/public/invitations/{TOK}", headers={"X-Tenant-Slug": "atelier-signore"}).status_code == 200
    assert httpx.get(f"{API}/public/invitations/{TOK}", headers={"X-Tenant-Slug": "atelier-demo"}).status_code == 404


def test_old_link_no_slug_works():
    assert httpx.get(f"{API}/public/invitations/{TOK}").status_code == 200
    assert httpx.get(f"{API}/public/iscrizione/SFI-2027-01").status_code == 200


def test_custom_host(sa):
    slug = f"tscheck-host-{uid()}"
    host = f"{slug}.example.com"
    r = httpx.post(f"{API}/platform/tenants", headers=H(sa), json={"nome": f"TEST Host {slug}", "slug": slug, "custom_host": host})
    assert r.status_code in (200, 201), r.text
    s = httpx.get(f"{API}/public/settings", headers={"X-Forwarded-Host": host})
    assert s.status_code == 200 and f"TEST Host {slug}" in s.text, s.text[:300]
    httpx.post(f"{API}/platform/tenants/{r.json()['id']}/sospendi", headers=H(sa))


def test_demo_branding_public():
    s = httpx.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-demo"})
    assert s.status_code == 200
    assert "#1F3A5F" in s.text and "Atelier Signore" not in s.text.replace("info@ateliersignore.it", ""), s.text[:400]
