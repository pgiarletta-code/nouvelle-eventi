import io
import os

import httpx
import qrcode
from conftest import API, H, uid

PUB = (os.environ.get("PUBLIC_APP_URL") or "https://app-progetto--0l69h1l3.preview.emergentagent.com").rstrip("/")


def _list(r):
    d = r.json()
    return d if isinstance(d, list) else d.get("items", [])


def test_signore_invite_link_and_qr(signore):
    c = httpx.post(f"{API}/contacts", headers=H(signore), json={"nome": "tscheck", "cognome": f"link{uid()}", "email": f"tscheck-link-{uid()}@example.com"})
    assert c.status_code in (200, 201), c.text
    cid = c.json()["id"]
    ev = httpx.post(f"{API}/events", headers=H(signore), json={"nome": "tscheck link", "codice": f"TSC-{uid()}".upper(), "tipologia": "sfilata",
                    "sede": "x", "data_inizio": "2027-05-01T18:00:00+02:00", "data_fine": "2027-05-01T20:00:00+02:00", "max_partecipanti": 10})
    assert ev.status_code in (200, 201), ev.text
    eid = ev.json()["id"]
    r = httpx.post(f"{API}/events/{eid}/invitations", headers=H(signore), json={"contact_ids": [cid]})
    assert r.status_code in (200, 201), r.text
    inv = next(i for i in _list(httpx.get(f"{API}/events/{eid}/invitations", headers=H(signore))) if i["contact_id"] == cid)
    expected = f"{PUB}/atelier-signore/invito/{inv['token']}"
    assert inv["link"] == expected, inv["link"]
    q = httpx.get(f"{API}/public/invitations/{inv['token']}/qr.png")
    assert q.status_code == 200
    buf = io.BytesIO()
    qrcode.make(expected, box_size=10, border=2).save(buf, format="PNG")
    assert q.content == buf.getvalue(), "QR does not encode tenant-prefixed invite link"


def test_demo_email_preview_branding(demo):
    ev = next(e for e in _list(httpx.get(f"{API}/events", headers=H(demo))) if e.get("codice") == "DEMO-2026-01")
    j = httpx.get(f"{API}/events/{ev['id']}/anteprima", headers=H(demo)).json()
    html = j["email_html"]
    assert "Atelier Signore" not in html and "ateliersignore.it" not in html
    assert "Powered by" in html and "Nouvelle Eventi" in html
    s = httpx.get(f"{API}/public/settings", headers={"X-Tenant-Slug": "atelier-demo"}).text
    assert "ateliersignore.it" not in s


def test_jobs_per_tenant(demo, signore):
    demo_ids = {e["id"] for e in _list(httpx.get(f"{API}/events", headers=H(demo)))}
    r = httpx.post(f"{API}/admin/jobs/promemoria", headers=H(demo))
    assert r.status_code == 200, r.text
    for x in r.json()["risultati"]:
        assert x["event_id"] in demo_ids, x
    d = httpx.post(f"{API}/followups/digest/invia", headers=H(demo))
    assert d.status_code == 200, d.text
    for x in d.json().get("dettagli", []):
        assert "ateliersignore" not in x["email"], x
