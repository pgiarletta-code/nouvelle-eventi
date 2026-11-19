import httpx
from conftest import API, H, uid


def _list(r):
    d = r.json()
    return d if isinstance(d, list) else d.get("items", [])


def test_signore_ids_404_in_demo(demo, signore):
    sev = _list(httpx.get(f"{API}/events", headers=H(signore)))
    sc = _list(httpx.get(f"{API}/contacts", headers=H(signore)))
    devs = _list(httpx.get(f"{API}/events", headers=H(demo)))
    assert all(not e["codice"].startswith("SFI") for e in devs)
    assert httpx.get(f"{API}/events/{sev[0]['id']}", headers=H(demo)).status_code == 404
    assert httpx.get(f"{API}/contacts/{sc[0]['id']}", headers=H(demo)).status_code == 404


def test_same_email_and_code_both_tenants(demo, signore):
    em = f"tscheck-iso-{uid()}@example.com"
    for t in (demo, signore):
        r = httpx.post(f"{API}/contacts", headers=H(t), json={"nome": "tscheck", "cognome": "iso", "email": em})
        assert r.status_code in (200, 201), r.text
    code = f"TSC-{uid()}".upper()
    for t in (demo, signore):
        r = httpx.post(f"{API}/events", headers=H(t), json={"nome": "tscheck iso", "codice": code, "tipologia": "sfilata",
                       "sede": "x", "data_inizio": "2027-05-01T18:00:00+02:00", "data_fine": "2027-05-01T20:00:00+02:00", "max_partecipanti": 10})
        assert r.status_code in (200, 201), r.text


def test_signore_code_at_demo_checkin(demo):
    evs = _list(httpx.get(f"{API}/checkin/events", headers=H(demo)))
    ev = next(e for e in evs if e.get("codice") == "DEMO-2026-01")
    r = httpx.post(f"{API}/checkin", headers=H(demo), json={"event_id": ev["id"], "valore": "SPOSA27", "metodo": "codice"})
    assert "Invito non valido" in r.text, r.text
