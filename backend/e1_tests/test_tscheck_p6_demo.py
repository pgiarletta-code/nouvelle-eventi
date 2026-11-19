import re
import httpx
from conftest import API, H, uid, login

URL = f"{API}/public/demo-requests"


def body(s, **kw):
    b = {"nome": "tscheck", "cognome": s, "azienda": f"tscheck-demo-{s}", "email": f"tscheck-{s}@example.com",
         "settore": "Atelier sposa", "messaggio": "test", "consenso_privacy": True}
    b.update(kw)
    return b


def ip():
    return f"10.250.{uid()[:2].__hash__() % 250}.{int(uid()[:2], 16)}"


def test_valid_submit_listed_and_stato_patch(sa):
    s = uid()
    r = httpx.post(URL, json=body(s), headers={"cf-connecting-ip": f"tscheck-{s}"}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["message"] == "Grazie! Ti contatteremo a breve"
    lst = httpx.get(f"{API}/platform/demo-requests", headers=H(sa), timeout=30).json()
    row = next(x for x in lst if x["azienda"] == f"tscheck-demo-{s}")
    assert row["stato"] == "nuova"
    p = httpx.patch(f"{API}/platform/demo-requests/{row['id']}", json={"stato": "contattata"}, headers=H(sa), timeout=30)
    assert p.status_code == 200, p.text
    lst = httpx.get(f"{API}/platform/demo-requests", headers=H(sa), timeout=30).json()
    assert next(x for x in lst if x["id"] == row["id"])["stato"] == "contattata"


def test_validation_errors_nothing_stored(sa):
    s = uid()
    r = httpx.post(URL, json=body(s, azienda="", consenso_privacy=False, email="bad"), headers={"cf-connecting-ip": f"tscheck-{s}"}, timeout=30)
    assert r.status_code == 422
    f = r.json()["detail"]["fields"]
    assert {"azienda", "consenso_privacy", "email"} <= set(f)
    lst = httpx.get(f"{API}/platform/demo-requests", headers=H(sa), timeout=30).json()
    assert not any(x["cognome"] == s for x in lst)


def test_rate_limit_sixth(sa):
    s = uid()
    hdr = {"cf-connecting-ip": f"tscheck-rl-{s}"}
    for i in range(5):
        assert httpx.post(URL, json=body(f"{s}{i}"), headers=hdr, timeout=30).status_code == 200
    r = httpx.post(URL, json=body(f"{s}x"), headers=hdr, timeout=30)
    assert r.status_code == 429
    assert r.json()["detail"] == "Troppi tentativi, riprova più tardi"


def test_tenant_admin_forbidden(signore):
    assert httpx.get(f"{API}/platform/demo-requests", headers=H(signore), timeout=30).status_code == 403


def test_invitation_email_jost(signore):
    evs = httpx.get(f"{API}/events", headers=H(signore), timeout=30).json()
    evs = evs if isinstance(evs, list) else evs.get("items", [])
    r = httpx.get(f"{API}/events/{evs[0]['id']}/anteprima", headers=H(signore), timeout=30)
    assert r.status_code == 200, r.text
    fams = re.findall(r"font-family:\s*([^;\"]+)", r.json()["email_html"])
    assert fams and all(f.strip().strip("'").startswith("Jost") for f in fams), fams[:5]
    assert not re.search(r"font-weight:\s*[123]00\b", r.json()["email_html"])


def test_login_routing():
    assert login("admin@ateliersignore.it", "Atelier2026!")["next"] == "area"
    assert login("superadmin@studionouvelle.it", "Nouvelle2026!")["next"] == "piattaforma"
    assert login("multi@studionouvelle.it", "Multi2026!")["next"] == "scegli-cliente"
    r = httpx.post(f"{API}/auth/login", json={"email": "tscheck-nouser@example.com", "password": "x"}, timeout=30)
    assert r.status_code in (400, 401) and "Credenziali non valide" in r.text
