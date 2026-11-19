# Phase 5 retest of iteration_5 fixes: user takeover guard, atomic tenant create, wordmark, suspended/unknown public pages, 401 on deactivated membership
import json
import os
import uuid

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
SUPER = ("superadmin@studionouvelle.it", "Nouvelle2026!")
DEMO = ("admin@atelierdemo.it", "Demo2026!")
SIGN = ("admin@ateliersignore.it", "Atelier2026!")
MSG_EXISTING = "Email già registrata: per associare un utente esistente contatta Studio Nouvelle"


def login(c):
    r = requests.post(f"{API}/auth/login", json={"email": c[0], "password": c[1]})
    assert r.status_code == 200, r.text
    return r.json()


def h(t):
    return {"Authorization": f"Bearer {t}"}


@pytest.fixture(scope="module")
def sa():
    return login(SUPER)["token"]


@pytest.fixture(scope="module")
def demo():
    return login(DEMO)["token"]


@pytest.fixture(scope="module")
def ctx(sa):
    """One TEST tenant (empty sender_name) + admin member + contact/event/invitation for public-page tests."""
    slug = f"test-fix-{uuid.uuid4().hex[:5]}"
    r = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_Fix {slug}", "slug": slug, "sender_name": "",
                                                      "colore_primario": "#224466", "colore_accento": "#AA5533"}, headers=h(sa))
    assert r.status_code == 200, r.text
    t = r.json()
    email = f"test_admin_{slug}@example.com"
    m = requests.post(f"{API}/platform/tenants/{t['id']}/members", json={"email": email, "name": "TEST Admin", "password": "TestPass123!",
                                                                         "role": "admin"}, headers=h(sa))
    assert m.status_code == 200, m.text
    tok = login((email, "TestPass123!"))["token"]
    c = requests.post(f"{API}/contacts", json={"nome": "TEST_Ospite", "cognome": "Fix", "email": f"delivered+{slug}@resend.dev"}, headers=h(tok))
    ev = requests.post(f"{API}/events", json={"nome": "TEST_Evento", "sede": "Salerno", "data_inizio": "2027-05-10T18:00",
                                              "data_fine": "2027-05-10T21:00", "max_partecipanti": 20}, headers=h(tok))
    token = None
    if c.status_code == 200 and ev.status_code == 200:
        requests.post(f"{API}/events/{ev.json()['id']}/invitations", json={"contact_ids": [c.json()["id"]]}, headers=h(tok))
        inv = requests.get(f"{API}/events/{ev.json()['id']}/invitations", headers=h(tok))
        data = inv.json()
        items = data if isinstance(data, list) else data.get("items", data.get("invitations", []))
        if items:
            token = items[0].get("token")
    out = {"tenant": t, "slug": slug, "email": email, "member": m.json(), "tok": tok, "inv_token": token,
           "event": ev.json() if ev.status_code == 200 else None, "contact_status": c.status_code, "event_status": ev.status_code,
           "event_text": ev.text[:300]}
    json.dump({k: v for k, v in out.items() if k != "tok"}, open("/tmp/p5fix.json", "w"))
    return out


class TestUserTakeover:
    def test_tenant_admin_cannot_attach_existing_email(self, demo):
        r = requests.post(f"{API}/users", json={"email": "admin@ateliersignore.it", "name": "X", "password": "Whatever123!",
                                                "role": "operatore"}, headers=h(demo))
        assert r.status_code == 422, r.text
        assert r.json()["detail"]["fields"]["email"] == MSG_EXISTING
        # Signore admin still logs in with original password
        login(SIGN)

    def test_patch_shared_user_name_password_403(self, demo):
        users = requests.get(f"{API}/users", headers=h(demo)).json()
        multi = next(u for u in users if u["email"] == "multi@studionouvelle.it")
        for body in ({"password": "Hijack12345!"}, {"name": "Hijacked"}):
            r = requests.patch(f"{API}/users/{multi['id']}", json=body, headers=h(demo))
            assert r.status_code == 403, r.text
        assert login(("multi@studionouvelle.it", "Multi2026!"))["next"] == "scegli-cliente"
        again = next(u for u in requests.get(f"{API}/users", headers=h(demo)).json() if u["id"] == multi["id"])
        assert again["name"] == multi["name"]

    def test_superadmin_can_attach_existing_user(self, sa, ctx):
        # attach the TEST admin of ctx tenant (existing user) to a second TEST tenant; never touch seed users
        slug2 = f"test-fix2-{uuid.uuid4().hex[:5]}"
        t2 = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug2}", "slug": slug2}, headers=h(sa)).json()
        r = requests.post(f"{API}/platform/tenants/{t2['id']}/members", json={"email": ctx["email"], "role": "operatore"}, headers=h(sa))
        assert r.status_code == 200, r.text
        mem = requests.get(f"{API}/platform/tenants/{t2['id']}/members", headers=h(sa)).json()
        assert any(u["email"] == ctx["email"] for u in mem)
        assert login((ctx["email"], "TestPass123!"))["next"] == "scegli-cliente"


class TestTenantCreate:
    def test_empty_sender_defaults_to_nome(self, ctx):
        t = ctx["tenant"]
        assert t["sender_name"] == t["nome"], t

    @pytest.mark.parametrize("bad", [{"colore_primario": "red"}, {"colore_accento": "#12345"}, {"reply_to": "not-an-email"}])
    def test_invalid_settings_no_orphan(self, sa, bad):
        slug = f"test-bad-{uuid.uuid4().hex[:5]}"
        r = requests.post(f"{API}/platform/tenants", json={"nome": f"TEST_{slug}", "slug": slug, "sender_name": "", **bad}, headers=h(sa))
        assert r.status_code == 422, r.text
        assert set(bad) <= set(r.json()["detail"]["fields"])
        assert not [t for t in requests.get(f"{API}/platform/tenants", headers=h(sa)).json() if t["slug"] == slug]


class TestWordmark:
    def test_logo_url_is_wordmark(self, ctx):
        assert ctx["tenant"]["logo_url"] == f"/api/public/wordmark.svg?t={ctx['slug']}"

    def test_wordmark_svg(self, ctx):
        r = requests.get(f"{API}/public/wordmark.svg", params={"t": ctx["slug"]})
        assert r.status_code == 200 and "image/svg+xml" in r.headers["content-type"]
        assert ctx["tenant"]["nome"].upper() in r.text and "#224466" in r.text

    def test_public_settings_logo(self, ctx):
        s = requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": ctx["slug"]}).json()
        assert "wordmark.svg" in json.dumps(s) and "/brand/logo.png" not in json.dumps(s)

    def test_signore_logo_unchanged(self):
        s = requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-signore"}).json()
        assert "wordmark" not in json.dumps(s)


class TestPublicUnavailable:
    def test_unknown_slug_404(self):
        r = requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "no-such-tenant-xyz"})
        assert r.status_code == 404

    def test_suspended_tenant_public_403_and_resolve(self, sa, ctx):
        tid = ctx["tenant"]["id"]
        try:
            assert requests.post(f"{API}/platform/tenants/{tid}/sospendi", headers=h(sa)).json()["stato"] == "sospeso"
            assert requests.get(f"{API}/public/settings", headers={"X-Tenant-Slug": ctx["slug"]}).status_code == 403
            if ctx["inv_token"]:
                assert requests.get(f"{API}/public/invitations/{ctx['inv_token']}").status_code == 403
                assert requests.get(f"{API}/public/resolve/{ctx['inv_token']}").status_code in (403, 404)
        finally:
            assert requests.post(f"{API}/platform/tenants/{tid}/riattiva", headers=h(sa)).json()["stato"] == "attivo"
        assert ctx["inv_token"], f"setup could not create invitation: {ctx['contact_status']} {ctx['event_status']} {ctx['event_text']}"


class TestDeactivatedMembership:
    def test_deactivated_token_401(self, sa, ctx):
        email = f"test_op_{ctx['slug']}@example.com"
        tid = ctx["tenant"]["id"]
        m = requests.post(f"{API}/platform/tenants/{tid}/members", json={"email": email, "name": "TEST Op", "password": "TestPass123!",
                                                                         "role": "operatore"}, headers=h(sa)).json()
        tok = login((email, "TestPass123!"))["token"]
        assert requests.get(f"{API}/auth/me", headers=h(tok)).status_code == 200
        requests.patch(f"{API}/platform/tenants/{tid}/members/{m['id']}", json={"attivo": False}, headers=h(sa))
        r = requests.get(f"{API}/auth/me", headers=h(tok))
        assert r.status_code == 401 and r.json()["detail"] == "Utente disattivato"
        r = requests.post(f"{API}/auth/login", json={"email": email, "password": "TestPass123!"})
        assert r.status_code in (401, 403), r.text


class TestBrandingLeaks:
    """Other-tenant defaults must not mention Atelier Signore (found in iteration_6)."""

    def test_demo_default_whatsapp_text_no_signore(self, demo):
        evs = requests.get(f"{API}/events", headers=h(demo)).json()
        evs = evs if isinstance(evs, list) else evs["items"]
        d = requests.get(f"{API}/events/{evs[0]['id']}/testi", headers=h(demo)).json()
        assert "Atelier Signore" not in json.dumps(d["predefiniti"], ensure_ascii=False)

    def test_new_tenant_privacy_no_signore_email(self, ctx):
        assert "ateliersignore" not in ctx["tenant"]["privacy_text"]

    def test_demo_ics_prodid(self):
        r = requests.get(f"{API}/public/invitations/Dhp_eTYIErA9gTBweMU_h-285j-7yZQe/calendar.ics", headers={"X-Tenant-Slug": "atelier-demo"})
        assert "Atelier Signore" not in r.text
