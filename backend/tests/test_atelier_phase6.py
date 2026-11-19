# Phase 6: landing/demo requests/platform demo tab/login routing/SEO/regression
import os
import time
import pytest
import requests
from pymongo import MongoClient
from bson import ObjectId

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
API = f"{BASE_URL}/api"
CREATED = []


def _mongo():
    env = dict(l.strip().split("=", 1) for l in open("/app/backend/.env") if "=" in l and not l.startswith("#"))
    c = MongoClient(env["MONGO_URL"].strip('"'))
    return c[env["DB_NAME"].strip('"')]


def login(email, pw):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def sa():
    return {"Authorization": f"Bearer {login('superadmin@studionouvelle.it', 'Nouvelle2026!')['token']}"}


@pytest.fixture(scope="module")
def tenant_admin():
    return {"Authorization": f"Bearer {login('admin@ateliersignore.it', 'Atelier2026!')['token']}"}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    db = _mongo()
    for i in CREATED:
        db.demo_requests.delete_one({"_id": ObjectId(i)})


def payload(n=0):
    return {"nome": "Mario", "cognome": "Rossi", "azienda": f"TEST_Azienda_{int(time.time())}_{n}",
            "email": f"delivered+demo{n}@resend.dev", "telefono": "+39 333 0000000",
            "settore": "Atelier sposa", "messaggio": "Test messaggio", "consenso_privacy": True}


# Validation
class TestDemoValidation:
    def test_empty_422_fields(self):
        r = requests.post(f"{API}/public/demo-requests", json={})
        assert r.status_code == 422
        f = r.json()["detail"]["fields"]
        assert set(["nome", "azienda", "email", "consenso_privacy"]) <= set(f)

    def test_bad_settore(self):
        p = payload(); p["settore"] = "Boh"
        r = requests.post(f"{API}/public/demo-requests", json=p)
        assert r.status_code == 422 and "settore" in r.json()["detail"]["fields"]


# Auth on platform endpoints
class TestDemoAuth:
    def test_tenant_admin_403(self, tenant_admin):
        assert requests.get(f"{API}/platform/demo-requests", headers=tenant_admin).status_code == 403

    def test_anon_401(self):
        assert requests.get(f"{API}/platform/demo-requests").status_code in (401, 403)

    def test_patch_tenant_admin_403(self, tenant_admin):
        r = requests.patch(f"{API}/platform/demo-requests/000000000000000000000000", json={"stato": "chiusa"}, headers=tenant_admin)
        assert r.status_code == 403


# Create + list + patch + rate limit
class TestDemoFlow:
    def test_create_list_patch_ratelimit(self, sa):
        r = requests.post(f"{API}/public/demo-requests", json=payload(1))
        if r.status_code == 429:
            pytest.skip("Rate limit already reached from this IP")
        assert r.status_code == 200 and r.json()["message"] == "Grazie! Ti contatteremo a breve"
        lst = requests.get(f"{API}/platform/demo-requests", headers=sa).json()
        mine = [d for d in lst if d["azienda"] == payload(1)["azienda"] or d["azienda"].endswith("_1") and d["azienda"].startswith("TEST_Azienda_")]
        assert mine, "created not in list"
        d = mine[0]; CREATED.append(d["id"])
        assert d["stato"] == "nuova" and d["email"] == "delivered+demo1@resend.dev" and d["settore"] == "Atelier sposa"
        assert d["telefono"] and d["messaggio"] == "Test messaggio" and d["created_at"]
        assert "ip" not in d and "_id" not in d
        # patch
        r = requests.patch(f"{API}/platform/demo-requests/{d['id']}", json={"stato": "contattata"}, headers=sa)
        assert r.status_code == 200 and r.json()["stato"] == "contattata"
        f = requests.get(f"{API}/platform/demo-requests", params={"stato": "contattata"}, headers=sa).json()
        assert any(x["id"] == d["id"] for x in f)
        assert all(x["stato"] == "contattata" for x in f)
        assert requests.patch(f"{API}/platform/demo-requests/{d['id']}", json={"stato": "xx"}, headers=sa).status_code == 422
        assert requests.patch(f"{API}/platform/demo-requests/000000000000000000000000", json={"stato": "chiusa"}, headers=sa).status_code == 404
        bad = requests.patch(f"{API}/platform/demo-requests/notanid", json={"stato": "chiusa"}, headers=sa)
        print("invalid id status", bad.status_code)
        assert bad.status_code in (400, 404, 422)
        # rate limit: keep posting until 429 (max 5 in window)
        codes = []
        for n in range(2, 8):
            rr = requests.post(f"{API}/public/demo-requests", json=payload(n))
            codes.append(rr.status_code)
            if rr.status_code == 429:
                assert rr.json()["detail"] == "Troppi tentativi, riprova più tardi"
                break
        print("codes", codes)
        assert 429 in codes and codes.count(200) <= 4
        for x in requests.get(f"{API}/platform/demo-requests", headers=sa).json():
            if x["azienda"].startswith("TEST_Azienda_") and x["id"] not in CREATED:
                CREATED.append(x["id"])


# Login routing + regression
class TestRegression:
    def test_login_next(self):
        assert login("superadmin@studionouvelle.it", "Nouvelle2026!")["next"] == "piattaforma"
        assert login("multi@studionouvelle.it", "Multi2026!")["next"] == "scegli-cliente"
        assert login("admin@ateliersignore.it", "Atelier2026!")["next"] == "area"
        assert login("ingresso@ateliersignore.it", "Ingresso2026!")["next"] == "area"

    def test_openapi(self):
        assert requests.get(f"{API}/openapi.json").status_code == 200

    def test_public_invite(self):
        r = requests.get(f"{API}/public/invitations/uCXEUtcBU6-oSkDRuKaP34f1_Rfcf0ye", headers={"X-Tenant-Slug": "atelier-signore"})
        print(r.status_code, r.text[:200])
        assert r.status_code == 200

    def test_landing_html_seo(self):
        h = requests.get(f"{BASE_URL}/").text
        assert "Nouvelle Eventi" in h and 'name="description"' in h and 'og:image' in h

    def test_og_image(self):
        r = requests.get(f"{BASE_URL}/landing/og-image.jpg")
        assert r.status_code == 200 and "image" in r.headers.get("content-type", "")
