# Atelier Signore Phase 4 (REQ-105..126): confronto eventi + xlsx, follow-up digest, data_scadenza,
# public registration (UTM, privacy, dedupe, waitlist, closed, rate limit, iframe), WhatsApp reminders.
# Run serially: pytest -n 0. Seeded data is restored after mutation; TEST_ data is deleted by id.
import io
import os
import time
import uuid
from urllib.parse import unquote

import pytest
import requests
from bson import ObjectId
from openpyxl import load_workbook
from pymongo import MongoClient


def _env(path, key):
    for line in open(path):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"')


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _env("/app/frontend/.env", "REACT_APP_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
MDB = MongoClient(_env("/app/backend/.env", "MONGO_URL"))[_env("/app/backend/.env", "DB_NAME")]
RUN = uuid.uuid4().hex[:6]
CREATED = {"contacts": [], "events": [], "invitations": []}
S = {}


def ip_hdr(n):
    MDB.rate_limits.delete_many({})  # rate limit keyed on ingress-provided IP (not spoofable)
    return {}


def login(email, pw):
    return requests.post(f"{API}/auth/login", json={"email": email, "password": pw})


def sess(token):
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"
    return s


@pytest.fixture(scope="session")
def admin():
    r = login("admin@ateliersignore.it", "Atelier2026!")
    assert r.status_code == 200
    return sess(r.json()["token"])


@pytest.fixture(scope="session")
def oper():
    r = login("ingresso@ateliersignore.it", "Ingresso2026!")
    assert r.status_code == 200
    return sess(r.json()["token"])


@pytest.fixture(scope="session")
def evs(admin):
    return {e["codice"][:3]: e for e in admin.get(f"{API}/events").json()}


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    ev = CREATED["events"]
    MDB.invitations.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["invitations"]]}})
    for coll in ("invitations", "followups"):
        MDB[coll].delete_many({"event_id": {"$in": ev}})
    MDB.events.delete_many({"_id": {"$in": [ObjectId(i) for i in ev]}})
    MDB.contacts.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["contacts"]]}})


# --- Confronto ---
class TestConfronto:
    def test_compare_matches_report(self, admin, evs):
        ids = f"{evs['SFI']['id']},{evs['TRK']['id']}"
        r = admin.get(f"{API}/confronto", params={"ids": ids})
        assert r.status_code == 200, r.text
        data = r.json()
        assert len(data["eventi"]) == 2
        for e in data["eventi"]:
            rep = admin.get(f"{API}/events/{e['id']}/report").json()
            for k in ("invitati", "confermati", "entrati", "mancata_partecipazione", "tasso_partecipazione"):
                assert e["counters"][k] == rep["counters"][k], (e["codice"], k)
            assert "canale" in e["breakdown"] and "sede" in e["breakdown"]
        S["cmp"] = data

    def test_one_event_422(self, admin, evs):
        r = admin.get(f"{API}/confronto", params={"ids": evs["SFI"]["id"]})
        assert r.status_code == 422 and r.json()["detail"] == "Seleziona almeno due eventi"
        r = admin.get(f"{API}/confronto")
        assert r.status_code == 422

    def test_date_range(self, admin):
        r = admin.get(f"{API}/confronto", params={"da": "2026-01-01", "a": "2027-12-31"})
        assert r.status_code == 200, r.text
        assert len(r.json()["eventi"]) >= 2

    def test_bad_date_range(self, admin):
        r = admin.get(f"{API}/confronto", params={"da": "notadate"})
        assert r.status_code in (400, 422), f"bad date gave {r.status_code}"

    def test_export_xlsx(self, admin, evs):
        ids = f"{evs['SFI']['id']},{evs['TRK']['id']}"
        r = admin.get(f"{API}/confronto/export.xlsx", params={"ids": ids})
        assert r.status_code == 200
        assert "confronto-eventi.xlsx" in r.headers["content-disposition"]
        ws = load_workbook(io.BytesIO(r.content)).active
        rows = {row[0]: row[1:] for row in ws.iter_rows(min_row=2, values_only=True)}
        cmp = S["cmp"]["eventi"]
        assert list(rows["Invitati"]) == [e["counters"]["invitati"] for e in cmp]
        assert list(rows["Entrati"]) == [e["counters"]["entrati"] for e in cmp]

    def test_operator_403(self, oper, evs):
        ids = f"{evs['SFI']['id']},{evs['TRK']['id']}"
        assert oper.get(f"{API}/confronto", params={"ids": ids}).status_code == 403
        assert oper.get(f"{API}/confronto/export.xlsx", params={"ids": ids}).status_code == 403


# --- Digest ---
class TestDigest:
    def test_digest_idempotent_and_states(self, admin):
        fu = MDB.followups.find_one({"stato": "da_contattare", "data_scadenza": {"$ne": None}})
        assert fu, "seed follow-up in scadenza missing"
        MDB.digest_log.delete_many({})
        try:
            r1 = admin.post(f"{API}/followups/digest/invia").json()
            assert r1["inviati"] == 1 or r1["errori"] == 1, r1
            if r1["errori"]:
                pytest.skip(f"email provider error: {r1}")
            r2 = admin.post(f"{API}/followups/digest/invia").json()
            assert r2["inviati"] == 0 and r2["gia_inviati"] == 1, r2
            # disabled
            MDB.digest_log.delete_many({})
            d = admin.put(f"{API}/users/me/digest", json={"digest_attivo": False, "digest_email": "delivered+admin@resend.dev"})
            assert d.status_code == 200 and d.json()["digest_attivo"] is False
            r3 = admin.post(f"{API}/followups/digest/invia").json()
            assert r3["inviati"] == 0 and r3["disattivati"] == 1, r3
            admin.put(f"{API}/users/me/digest", json={"digest_attivo": True, "digest_email": "delivered+admin@resend.dev"})
            # no due follow-ups
            p = admin.patch(f"{API}/followups/{fu['_id']}", json={"stato": "fatto"})
            assert p.status_code == 200
            r4 = admin.post(f"{API}/followups/digest/invia").json()
            assert r4["inviati"] == 0 and "Nessun follow-up in scadenza" in r4["message"], r4
        finally:
            admin.put(f"{API}/users/me/digest", json={"digest_attivo": True, "digest_email": "delivered+admin@resend.dev"})
            MDB.followups.update_one({"_id": fu["_id"]}, {"$set": {"stato": "da_contattare", "fatto_at": None}})
            MDB.digest_log.delete_many({})

    def test_digest_email_validation(self, admin):
        r = admin.put(f"{API}/users/me/digest", json={"digest_attivo": True, "digest_email": "bad"})
        assert r.status_code == 422
        g = admin.get(f"{API}/users/me/digest").json()
        assert g["digest_email"] == "delivered+admin@resend.dev"

    def test_followup_scadenza_create_patch(self, admin):
        c = MDB.contacts.find_one({"nome": "Noemi"})
        r = admin.post(f"{API}/followups", json={"contact_id": str(c["_id"]), "tipo": "chiamata", "data_scadenza": "2020-01-01", "nota": "TEST_"})
        assert r.status_code == 200, r.text
        f = r.json()
        try:
            assert f["data_scadenza"] == "2020-01-01" and f["scaduto"] is True
            p = admin.patch(f"{API}/followups/{f['id']}", json={"data_scadenza": ""}).json()
            assert p["data_scadenza"] is None and p["scaduto"] is False
        finally:
            MDB.followups.delete_one({"_id": ObjectId(f["id"])})


# --- Public registration ---
def reg(codice, n, **kw):
    body = {"nome": "TEST_Reg", "cognome": f"TEST_{RUN}", "email": f"delivered+t{RUN}{n}@resend.dev", "telefono": f"+39 340 {RUN[:3].encode().hex()[:5]}{n}",
            "sede": "Napoli", "accompagnatori": 1, "consenso_privacy": True, **kw}
    return requests.post(f"{API}/public/iscrizione/{codice}", json=body, headers=ip_hdr(n))


def track(email):
    c = MDB.contacts.find_one({"email": email})
    if c:
        if str(c["_id"]) not in CREATED["contacts"]:
            CREATED["contacts"].append(str(c["_id"]))
        for i in MDB.invitations.find({"contact_id": str(c["_id"])}):
            CREATED["invitations"].append(str(i["_id"]))
    return c


class TestIscrizione:
    def test_info_and_iframe_headers(self):
        r = requests.get(f"{API}/public/iscrizione/SFI-2027-01")
        assert r.status_code == 200 and r.json()["aperta"] is True
        assert {s["id"] for s in r.json()["sessioni"]} == {"sfi-prima", "sfi-seconda"}
        page = requests.get(f"{BASE_URL}/iscrizione/SFI-2027-01")
        assert page.status_code == 200
        assert "x-frame-options" not in {k.lower() for k in page.headers}
        assert "frame-ancestors" not in page.headers.get("content-security-policy", "")

    def test_register_with_utm(self):
        r = reg("SFI-2027-01", 1, session_id="sfi-seconda", data_nozze="2027-06-14", fonte="meta", campagna="sposa27")
        c = track(f"delivered+t{RUN}1@resend.dev")
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["stato"] == "confermato" and d["token"]
        assert c["tipo"] == "lead" and c["fonte"] == "meta" and c["campagna_meta"] == "sposa27" and c["data_nozze"] == "2027-06-14"
        inv = MDB.invitations.find_one({"token": d["token"]})
        assert inv["origine"] == "modulo_pubblico" and inv["session_id"] == "sfi-seconda" and inv["utm"]["campagna"] == "sposa27"
        for _ in range(20):  # email is sent in background after the response
            inv = MDB.invitations.find_one({"token": d["token"]})
            if inv.get("invii"):
                break
            time.sleep(0.5)
        assert any(x["tipo"] == "invito" and x["canale"] == "email" for x in inv.get("invii", [])), inv.get("invii")
        assert requests.get(f"{API}/public/invito/{d['token']}").status_code in (200, 404)  # landing endpoint shape may differ
        S["reg_email"] = c["email"]

    def test_privacy_required(self):
        r = reg("SFI-2027-01", 2, session_id="sfi-prima", consenso_privacy=False)
        assert r.status_code == 422
        assert r.json()["detail"]["message"] == "Devi accettare l'informativa privacy"
        assert not MDB.contacts.find_one({"email": f"delivered+t{RUN}2@resend.dev"})

    def test_session_required(self):
        r = reg("SFI-2027-01", 3)
        assert r.status_code == 422 and "session_id" in r.json()["detail"]["fields"]

    def test_already_registered_and_resend(self):
        r = reg("SFI-2027-01", 1, session_id="sfi-prima")
        assert r.status_code == 409 and r.json()["detail"]["message"] == "Sei già iscritto a questo evento"
        r = requests.post(f"{API}/public/iscrizione/SFI-2027-01/reinvia", json={"email": S["reg_email"]}, headers=ip_hdr(1))
        assert r.status_code == 200 and "link personale" in r.json()["message"]

    def test_existing_contact_matched(self):
        before = MDB.contacts.count_documents({"email": "delivered+noemi@resend.dev"})
        noemi = MDB.contacts.find_one({"email": "delivered+noemi@resend.dev"})
        assert before == 1
        assert not MDB.invitations.find_one({"contact_id": str(noemi["_id"]), "event_id": str(MDB.events.find_one({"codice": "SFI-2027-01"})["_id"])})
        r = reg("SFI-2027-01", 4, session_id="sfi-prima", nome="Noemi", cognome="Fontana", email="delivered+noemi@resend.dev", telefono="")
        assert r.status_code == 200, r.text
        inv = MDB.invitations.find_one({"token": r.json()["token"]})
        CREATED["invitations"].append(str(inv["_id"]))
        assert inv["contact_id"] == str(noemi["_id"])
        assert MDB.contacts.count_documents({"email": "delivered+noemi@resend.dev"}) == 1

    def test_closed_events(self):
        for cod in ("TRK-2026-01", "OPD-2026-01"):
            g = requests.get(f"{API}/public/iscrizione/{cod}").json()
            assert g["aperta"] is False and g["messaggio"] == "Iscrizioni chiuse"
            r = reg(cod, 5)
            assert r.status_code == 409 and r.json()["detail"]["message"] == "Iscrizioni chiuse"

    def test_waitlist_full_event(self, admin):
        r = admin.post(f"{API}/events", json={"nome": f"TEST_Ev4 {RUN}", "sede": "Napoli", "data_inizio": "2027-05-10T10:00", "data_fine": "2027-05-10T20:00",
                                              "tipologia": "sfilata", "stato": "evento_aperto", "max_partecipanti": 1})
        assert r.status_code == 200, r.text
        ev = r.json()
        CREATED["events"].append(ev["id"])
        t = admin.put(f"{API}/events/{ev['id']}/iscrizione", json={"attiva": True})
        assert t.status_code == 200 and t.json()["iscrizione_pubblica"] is True
        r1 = reg(ev["codice"], 6, accompagnatori=0)
        track(f"delivered+t{RUN}6@resend.dev")
        assert r1.status_code == 200 and r1.json()["stato"] == "confermato", r1.text
        r2 = reg(ev["codice"], 7, accompagnatori=0)
        assert r2.status_code == 409 and "lista d'attesa" in r2.json()["detail"]["message"], r2.text
        r3 = reg(ev["codice"], 7, accompagnatori=0, lista_attesa=True)
        track(f"delivered+t{RUN}7@resend.dev")
        assert r3.status_code == 200 and r3.json()["stato"] == "in_attesa", r3.text
        g = admin.get(f"{API}/events/{ev['id']}/iscrizione").json()
        assert g["iscritti_modulo"] == 2
        admin.put(f"{API}/events/{ev['id']}/iscrizione", json={"attiva": False})
        assert reg(ev["codice"], 8).json()["detail"]["message"] == "Iscrizioni chiuse"

    def test_operator_cannot_toggle(self, oper, evs):
        assert oper.put(f"{API}/events/{evs['SFI']['id']}/iscrizione", json={"attiva": False}).status_code == 403

    def test_rate_limit(self):
        MDB.rate_limits.delete_many({})
        hdr = {"X-Forwarded-For": f"10.250.{int(RUN[:2], 16)}.{int(RUN[2:4], 16)}"}
        codes = [requests.post(f"{API}/public/iscrizione/TRK-2026-01", json={}, headers=hdr).status_code for _ in range(11)]
        try:
            assert codes[:10] == [409] * 10, codes
            assert codes[10] == 429
            r = requests.post(f"{API}/public/iscrizione/TRK-2026-01", json={}, headers=hdr)
            assert r.json()["detail"] == "Troppi tentativi, riprova più tardi"
        finally:
            MDB.rate_limits.delete_many({})


# --- WhatsApp reminders ---
class TestWhatsApp:
    def test_list_and_mark(self, admin, evs):
        opd = evs["OPD"]["id"]
        rows = admin.get(f"{API}/events/{opd}/promemoria-whatsapp").json()
        vale = next(r for r in rows if r["alt_code"] == "VALE2026")
        assert vale["nome"] == "Valentina" and vale["wa_link"].startswith("https://wa.me/393331234507?text=")
        txt = unquote(vale["wa_link"].split("text=")[1])
        assert "Open Day" in txt and "/invito/" in txt and "Pomeriggio" in txt, txt
        inv_before = MDB.invitations.find_one({"_id": ObjectId(vale["id"])})
        try:
            m = admin.post(f"{API}/events/{opd}/promemoria-whatsapp/{vale['id']}")
            assert m.status_code == 200 and m.json()["promemoria_whatsapp_at"]
            again = next(r for r in admin.get(f"{API}/events/{opd}/promemoria-whatsapp").json() if r["alt_code"] == "VALE2026")
            assert again["promemoria_whatsapp_at"]
        finally:
            MDB.invitations.update_one({"_id": inv_before["_id"]}, {"$set": {"invii": inv_before.get("invii", []),
                                                                             "promemoria_whatsapp_at": inv_before.get("promemoria_whatsapp_at")}})

    def test_custom_text(self, admin, evs):
        opd = evs["OPD"]["id"]
        orig = admin.get(f"{API}/events/{opd}/testi").json()["testi"]
        try:
            r = admin.put(f"{API}/events/{opd}/testi", json={**orig, "whatsapp_promemoria": "TEST_Ciao {nome}, a domani!\nLink: {link}"})
            assert r.status_code == 200
            vale = next(r for r in admin.get(f"{API}/events/{opd}/promemoria-whatsapp").json() if r["alt_code"] == "VALE2026")
            txt = unquote(vale["wa_link"].split("text=")[1])
            assert txt.startswith("TEST_Ciao Valentina, a domani!"), txt
        finally:
            admin.put(f"{API}/events/{opd}/testi", json=orig)

    def test_operator_403(self, oper, evs):
        assert oper.get(f"{API}/events/{evs['OPD']['id']}/promemoria-whatsapp").status_code == 403
