# Phase 5 multi-tenant regression tests (auth, platform, isolation, public, theming, migration)
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"

SUPER = ("superadmin@studionouvelle.it", "Nouvelle2026!")
DEMO = ("admin@atelierdemo.it", "Demo2026!")
MULTI = ("multi@studionouvelle.it", "Multi2026!")
SIGN = ("admin@ateliersignore.it", "Atelier2026!")
INGR = ("ingresso@ateliersignore.it", "Ingresso2026!")
ACCO = ("accoglienza@ateliersignore.it", "Accoglienza2026!")
DEMO_TOKEN = "9H2VPkgYri6SP3VODWMURpVzwxcLQWq9"
DEMI_TOKEN = "Dhp_eTYIErA9gTBweMU_h-285j-7yZQe"
SIGN_TOKEN = "uCXEUtcBU6-oSkDRuKaP34f1_Rfcf0ye"


def login(creds):
    r = requests.post(f"{API}/auth/login", json={"email": creds[0], "password": creds[1]})
    assert r.status_code == 200, r.text
    return r.json()


def h(tok):
    return {"Authorization": f"Bearer {tok}"}


@pytest.fixture(scope="module")
def sa():
    return login(SUPER)["token"]


@pytest.fixture(scope="module")
def tenants(sa):
    r = requests.get(f"{API}/platform/tenants", headers=h(sa))
    assert r.status_code == 200
    return {t["slug"]: t for t in r.json()}


@pytest.fixture(scope="module")
def demo_tok():
    return login(DEMO)["token"]


@pytest.fixture(scope="module")
def sign_tok():
    return login(SIGN)["token"]


# --- Auth / login routing ---
class TestAuth:
    def test_openapi(self):
        r = requests.get(f"{API}/openapi.json")
        assert r.status_code == 200 and "paths" in r.json()

    def test_superadmin_login(self):
        d = login(SUPER)
        assert d["next"] == "piattaforma" and d["user"]["is_superadmin"] is True

    def test_signore_users_single_tenant(self):
        for c, role in ((SIGN, "admin"), (INGR, "operatore"), (ACCO, "operatore")):
            d = login(c)
            assert d["next"] == "area"
            assert d["user"]["tenant"]["slug"] == "atelier-signore"
            assert d["user"]["role"] == role

    def test_demo_admin_login(self):
        d = login(DEMO)
        assert d["next"] == "area" and d["user"]["tenant"]["slug"] == "atelier-demo"

    def test_multi_chooser_and_select(self):
        d = login(MULTI)
        assert d["next"] == "scegli-cliente"
        slugs = {t["slug"]: t["id"] for t in d["tenants"]}
        assert {"atelier-signore", "atelier-demo"} <= set(slugs)
        # pre-selection token cannot use admin APIs
        assert requests.get(f"{API}/events", headers=h(d["token"])).status_code == 403
        r = requests.post(f"{API}/auth/select-tenant", json={"tenant_id": slugs["atelier-signore"]}, headers=h(d["token"]))
        me = requests.get(f"{API}/auth/me", headers=h(r.json()["token"])).json()
        assert me["role"] == "operatore" and me["tenant"]["slug"] == "atelier-signore"
        assert requests.get(f"{API}/events", headers=h(r.json()["token"])).status_code == 403
        r = requests.post(f"{API}/auth/select-tenant", json={"tenant_id": slugs["atelier-demo"]}, headers=h(d["token"]))
        me = requests.get(f"{API}/auth/me", headers=h(r.json()["token"])).json()
        assert me["role"] == "admin" and me["tenant"]["slug"] == "atelier-demo"

    def test_select_foreign_tenant_404(self, demo_tok, tenants):
        r = requests.post(f"{API}/auth/select-tenant", json={"tenant_id": tenants["atelier-signore"]["id"]}, headers=h(demo_tok))
        assert r.status_code == 404

    def test_superadmin_no_tenant_cannot_read_events(self, sa):
        assert requests.get(f"{API}/events", headers=h(sa)).status_code == 403

    def test_non_superadmin_platform_forbidden(self, demo_tok):
        assert requests.get(f"{API}/platform/tenants", headers=h(demo_tok)).status_code == 403


# --- Platform tenants CRUD + members ---
class TestPlatform:
    def test_list_has_counters(self, tenants):
        assert "atelier-signore" in tenants and "atelier-demo" in tenants
        c = tenants["atelier-demo"]["contatori"]
        assert c["eventi"] >= 1 and c["contatti"] >= 4

    def test_slug_validation(self, sa):
        for slug in ("Bad Slug", "api", "invito", "atelier-demo", ""):
            r = requests.post(f"{API}/platform/tenants", json={"nome": "TEST_x", "slug": slug}, headers=h(sa))
            assert r.status_code == 422, (slug, r.text)
            assert "slug" in r.json()["detail"]["fields"]

    def test_create_tenant_member_login(self, sa):
        slug = f"test-{uuid.uuid4().hex[:6]}"
        r = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug, "colore_primario": "#112233",
                                                          "colore_accento": "#445566"}, headers=h(sa))
        assert r.status_code == 200, r.text
        t = r.json()
        assert t["slug"] == slug and t["colore_primario"] == "#112233" and t["stato"] == "attivo"
        g = requests.get(f"{API}/platform/tenants/{t['id']}", headers=h(sa)).json()
        assert g["nome"] == f"TEST_{slug}"
        email = f"test_{slug}@example.com"
        r = requests.post(f"{API}/platform/tenants/{t['id']}/members", json={"email": email, "name": "TEST User", "password": "TestPass123!",
                                                                             "role": "admin"}, headers=h(sa))
        assert r.status_code == 200, r.text
        d = login((email, "TestPass123!"))
        assert d["next"] == "area" and d["user"]["tenant"]["slug"] == slug
        ev = requests.get(f"{API}/events", headers=h(d["token"]))
        assert ev.status_code == 200 and ev.json() == [] or (isinstance(ev.json(), dict) and not ev.json().get("items"))
        ct = requests.get(f"{API}/contacts", headers=h(d["token"]))
        assert ct.status_code == 200
        # suspend -> login 403 Cliente sospeso
        r = requests.post(f"{API}/platform/tenants/{t['id']}/sospendi", headers=h(sa))
        assert r.json()["stato"] == "sospeso"
        r = requests.post(f"{API}/auth/login", json={"email": email, "password": "TestPass123!"})
        assert r.status_code == 403 and r.json()["detail"] == "Cliente sospeso"
        assert requests.get(f"{API}/events", headers=h(d["token"])).status_code == 403
        assert requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": slug}).status_code in (403, 404)
        r = requests.post(f"{API}/platform/tenants/{t['id']}/riattiva", headers=h(sa))
        assert r.json()["stato"] == "attivo"
        assert login((email, "TestPass123!"))["next"] == "area"

    def test_create_tenant_empty_sender_is_atomic(self, sa):
        # UI sends sender_name "" -> must default to nome; on any 422 no tenant must be persisted
        slug = f"test-{uuid.uuid4().hex[:6]}"
        r = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug, "sender_name": "",
                                                          "colore_primario": "#112233", "colore_accento": "#445566"}, headers=h(sa))
        listed = [t for t in requests.get(f"{API}/platform/tenants", headers=h(sa)).json() if t["slug"] == slug]
        if r.status_code != 200:
            assert not listed, f"tenant persisted despite {r.status_code}: {r.text}"
        assert r.status_code == 200, r.text

    def test_new_tenant_no_foreign_logo(self, sa):
        slug = f"test-{uuid.uuid4().hex[:6]}"
        t = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug, "sender_name": "TEST"}, headers=h(sa)).json()
        assert t["logo_url"] != "/brand/logo.png", "new tenant falls back to Atelier Signore logo"

    def test_tenant_admin_cannot_takeover_foreign_user(self, sa, demo_tok):
        slug = f"test-{uuid.uuid4().hex[:6]}"
        t = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug, "sender_name": "TEST"}, headers=h(sa)).json()
        email = f"test_victim_{slug}@example.com"
        requests.post(f"{API}/platform/tenants/{t['id']}/members", json={"email": email, "name": "TEST Victim", "password": "Victim123!",
                                                                         "role": "admin"}, headers=h(sa))
        r = requests.post(f"{API}/users", json={"email": email, "role": "operatore"}, headers=h(demo_tok))
        if r.status_code == 200:
            uid = r.json()["id"]
            p = requests.patch(f"{API}/users/{uid}", json={"password": "Hijacked123!"}, headers=h(demo_tok))
            hijacked = requests.post(f"{API}/auth/login", json={"email": email, "password": "Hijacked123!"}).status_code == 200
            requests.patch(f"{API}/users/{uid}", json={"attivo": False}, headers=h(demo_tok))
            assert not (p.status_code == 200 and hijacked), "tenant admin changed global password of a user of another tenant"

    def test_impersonation_audit(self, sa, tenants):
        tid = tenants["atelier-demo"]["id"]
        r = requests.post(f"{API}/auth/select-tenant", json={"tenant_id": tid}, headers=h(sa))
        tok = r.json()["token"]
        me = requests.get(f"{API}/auth/me", headers=h(tok)).json()
        assert me["impersonating"] is True and me["tenant"]["slug"] == "atelier-demo"
        # write action without creating data (no contact delete endpoint): re-save current settings
        cur = requests.get(f"{API}/settings", headers=h(tok)).json()
        w = requests.put(f"{API}/settings", json={"colore_primario": cur["colore_primario"]}, headers=h(tok))
        assert w.status_code == 200, w.text
        aud = requests.get(f"{API}/platform/tenants/{tid}/audit", headers=h(sa)).json()
        assert any(a["method"] == "PUT" and a["path"] == "/api/settings" for a in aud)
        assert any(a["method"] == "ENTRA" for a in aud)
        ex = requests.post(f"{API}/auth/exit-tenant", headers=h(tok)).json()["token"]
        assert requests.get(f"{API}/auth/me", headers=h(ex)).json()["tenant"] is None

    def test_migration_log(self, sa):
        r = requests.get(f"{API}/platform/migration", headers=h(sa))
        assert r.status_code == 200 and len(r.json()) >= 1
        assert all(m["zero_loss"] for m in r.json())


# --- Isolation ---
class TestIsolation:
    def test_demo_sees_only_own(self, demo_tok):
        ev = requests.get(f"{API}/events", headers=h(demo_tok)).json()
        codes = [e["codice"] for e in ev]
        assert codes == ["DEMO-2026-01"], codes
        ct = requests.get(f"{API}/contacts", headers=h(demo_tok)).json()
        items = ct if isinstance(ct, list) else ct.get("items", [])
        assert len(items) == 4, len(items)

    def test_foreign_ids_404(self, demo_tok, sign_tok):
        sev = requests.get(f"{API}/events", headers=h(sign_tok)).json()
        sid = sev[0]["id"]
        assert requests.get(f"{API}/events/{sid}", headers=h(demo_tok)).status_code == 404
        assert requests.get(f"{API}/events/{sid}/report", headers=h(demo_tok)).status_code == 404
        ct = requests.get(f"{API}/contacts", headers=h(sign_tok)).json()
        items = ct if isinstance(ct, list) else ct.get("items", [])
        assert requests.get(f"{API}/contacts/{items[0]['id']}", headers=h(demo_tok)).status_code == 404
        assert requests.patch(f"{API}/contacts/{items[0]['id']}", json={"note": "x"}, headers=h(demo_tok)).status_code in (404, 405)

    def test_same_codice_in_two_tenants(self, sa, tenants):
        slug = f"test-{uuid.uuid4().hex[:6]}"
        t = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug}, headers=h(sa)).json()
        tok = requests.post(f"{API}/auth/select-tenant", json={"tenant_id": t["id"]}, headers=h(sa)).json()["token"]
        r = requests.post(f"{API}/contacts", json={"nome": "TEST_Giulia", "cognome": "Dup", "email": "delivered+giulia@resend.dev"}, headers=h(tok))
        assert r.status_code in (200, 201), r.text
        demo_ev = requests.get(f"{API}/events", headers=h(login(DEMO)["token"])).json()[0]
        payload = {k: v for k, v in demo_ev.items() if k not in ("id", "_id", "tenant_id", "stato", "created_at", "updated_at", "contatori", "counters")
                   and not isinstance(v, (dict,))}
        payload["codice"] = "DEMO-2026-01"
        r = requests.post(f"{API}/events", json=payload, headers=h(tok))
        assert r.status_code in (200, 201), r.text


# --- Public pages by tenant ---
class TestPublic:
    def test_demo_iscrizione(self):
        r = requests.get(f"{API}/public/iscrizione/DEMO-2026-01", headers={"X-Tenant-Slug": "atelier-demo"})
        assert r.status_code == 200, r.text

    def test_demo_iscrizione_wrong_tenant(self):
        r = requests.get(f"{API}/public/iscrizione/DEMO-2026-01", headers={"X-Tenant-Slug": "atelier-signore"})
        assert r.status_code == 404

    def test_invitation_tenant_scope(self):
        assert requests.get(f"{API}/public/invitations/{DEMO_TOKEN}", headers={"X-Tenant-Slug": "atelier-demo"}).status_code == 200
        assert requests.get(f"{API}/public/invitations/{DEMO_TOKEN}", headers={"X-Tenant-Slug": "atelier-signore"}).status_code == 404
        assert requests.get(f"{API}/public/invitations/{SIGN_TOKEN}", headers={"X-Tenant-Slug": "atelier-demo"}).status_code == 404
        assert requests.get(f"{API}/public/invitations/{DEMO_TOKEN}", headers={"X-Tenant-Slug": "nope-x"}).status_code == 404

    def test_legacy_resolve(self):
        assert requests.get(f"{API}/public/resolve/{DEMO_TOKEN}").json()["slug"] == "atelier-demo"
        assert requests.get(f"{API}/public/resolve/{SIGN_TOKEN}").json()["slug"] == "atelier-signore"
        assert requests.get(f"{API}/public/resolve").json()["slug"] == "atelier-signore"

    def test_public_settings_theme(self):
        d = requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-demo"}).json()
        assert d.get("colore_primario", "").upper() == "#1F3A5F", d

    def test_invite_links_prefixed(self, demo_tok):
        ev = requests.get(f"{API}/events", headers=h(demo_tok)).json()[0]
        r = requests.get(f"{API}/events/{ev['id']}/invitations", headers=h(demo_tok))
        assert r.status_code == 200, r.text
        body = r.text
        assert "/atelier-demo/invito/" in body, body[:500]


# --- Theming / settings ---
class TestSettings:
    def test_invalid_hex(self, demo_tok):
        r = requests.put(f"{API}/settings", json={"colore_primario": "zzz"}, headers=h(demo_tok))
        assert r.status_code == 422

    def test_color_isolated(self, demo_tok):
        cur = requests.get(f"{API}/settings", headers=h(demo_tok)).json()
        orig = cur["colore_primario"]
        r = requests.put(f"{API}/settings", json={"colore_primario": "#123456"}, headers=h(demo_tok))
        assert r.status_code == 200, r.text
        s = requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-signore"}).json()
        assert s["colore_primario"].upper() != "#123456"
        assert requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-demo"}).json()["colore_primario"] == "#123456"
        requests.put(f"{API}/settings", json={"colore_primario": orig}, headers=h(demo_tok))
        assert requests.get(f"{API}/settings", headers=h(demo_tok)).json()["colore_primario"] == orig
