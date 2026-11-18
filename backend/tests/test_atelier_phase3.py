# Atelier Signore Phase 3 (REQ-79..104): users/permissions, access points, check-out/re-entry, block, fuori lista,
# notes/anomalies, live, report, follow-up, Excel export. Destructive flows use a TEST_ event; seeded data is read-only.
import io
import os
import uuid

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
CREATED = {"contacts": [], "events": [], "users": []}
S = {}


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
    assert r.status_code == 200 and r.json()["user"]["puo_fuori_lista"] is False
    return sess(r.json()["token"])


@pytest.fixture(scope="session")
def acco():
    r = login("accoglienza@ateliersignore.it", "Accoglienza2026!")
    assert r.status_code == 200 and r.json()["user"]["puo_fuori_lista"] is True
    return sess(r.json()["token"])


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    ev = CREATED["events"]
    for coll in ("invitations", "checkin_logs", "anomalies", "followups"):
        MDB[coll].delete_many({"event_id": {"$in": ev}})
    MDB.events.delete_many({"_id": {"$in": [ObjectId(i) for i in ev]}})
    MDB.contacts.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["contacts"]]}})
    MDB.users.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["users"]]}})


def mk_contact(admin, **kw):
    r = admin.post(f"{API}/contacts", json={"nome": "TEST_N", "cognome": f"TEST_C{RUN}", "tipo": "lead", "sede": "Salerno", **kw})
    assert r.status_code == 200, r.text
    CREATED["contacts"].append(r.json()["id"])
    return r.json()


@pytest.fixture(scope="session")
def tev(admin):
    r = admin.post(f"{API}/events", json={"nome": f"TEST_Ev3 {RUN}", "sede": "Salerno", "data_inizio": "2027-05-10T10:00",
                                          "data_fine": "2027-05-10T20:00", "tipologia": "sfilata", "stato": "evento_aperto"})
    assert r.status_code == 200, r.text
    ev = r.json()
    CREATED["events"].append(ev["id"])
    r = admin.put(f"{API}/events/{ev['id']}/accesso", json={"punti_accesso": ["TEST_A", "TEST_B", " TEST_A "], "checkout_attivo": True})
    assert r.status_code == 200 and r.json() == {"punti_accesso": ["TEST_A", "TEST_B"], "checkout_attivo": True}
    cs = [mk_contact(admin, email=f"test_{RUN}_{i}@example.com", telefono=f"+3933300{RUN[:3].encode().hex()[:4]}{i}") for i in range(3)]
    r = admin.post(f"{API}/events/{ev['id']}/invitations", json={"contact_ids": [c["id"] for c in cs]})
    assert r.status_code == 200, r.text
    invs = {i["contact_id"]: i for i in admin.get(f"{API}/events/{ev['id']}/invitations").json()}
    return {"id": ev["id"], "codice": ev["codice"], "contacts": cs, "invs": [invs[c["id"]] for c in cs]}


def ck(s, ev_id, code, **kw):
    return s.post(f"{API}/checkin", json={"event_id": ev_id, "valore": code, **kw})


# --- Auth / permissions ---
class TestPermissions:
    def test_bcrypt_and_operator_403(self, oper, admin):
        assert MDB.users.find_one({"email": "admin@ateliersignore.it"})["password_hash"].startswith("$2b$")
        ev = next(e for e in admin.get(f"{API}/events").json() if e["codice"] == "SFI-2027-01")
        S["sfi"] = ev["id"]
        for path in ("/users", "/followups", f"/events/{ev['id']}/report", f"/events/{ev['id']}/live", f"/events/{ev['id']}/export.xlsx",
                     f"/events/{ev['id']}/anomalie"):
            assert oper.get(f"{API}{path}").status_code == 403, path
        assert requests.get(f"{BASE_URL}/api/openapi.json").status_code == 200

    def test_user_create_toggle_deactivate(self, admin):
        email = f"test_op_{RUN}@example.com"
        r = admin.post(f"{API}/users", json={"name": "", "email": "bad", "password": "x", "role": "operatore"})
        assert r.status_code == 422 and set(r.json()["detail"]["fields"]) >= {"name", "email", "password"}
        r = admin.post(f"{API}/users", json={"name": f"TEST_Op {RUN}", "email": email, "password": "TestPass123!", "role": "operatore"})
        assert r.status_code == 200, r.text
        u = r.json()
        CREATED["users"].append(u["id"])
        assert u["puo_fuori_lista"] is False and u["attivo"] is True and "password_hash" not in u
        assert admin.post(f"{API}/users", json={"name": "x", "email": email, "password": "TestPass123!"}).status_code == 422
        r = login(email, "TestPass123!")
        assert r.status_code == 200 and r.json()["user"]["role"] == "operatore"
        tok = r.json()["token"]
        assert admin.patch(f"{API}/users/{u['id']}", json={"puo_fuori_lista": True}).json()["puo_fuori_lista"] is True
        assert any(x["email"] == email and x["puo_fuori_lista"] for x in admin.get(f"{API}/users").json())
        assert admin.patch(f"{API}/users/{u['id']}", json={"attivo": False}).json()["attivo"] is False
        r = login(email, "TestPass123!")
        assert r.status_code == 403 and r.json()["detail"] == "Utente disattivato"
        assert sess(tok).get(f"{API}/checkin/events").status_code == 401
        me = MDB.users.find_one({"email": "admin@ateliersignore.it"})
        assert admin.patch(f"{API}/users/{me['_id']}", json={"attivo": False}).status_code == 422


# --- Check-in: access points, checkout, re-entry, block ---
class TestCheckinFlow:
    def test_access_point_and_repeat(self, oper, tev):
        a = tev["invs"][0]["alt_code"]
        assert ck(oper, tev["id"], a, punto_accesso="NOPE").status_code == 422
        r = ck(oper, tev["id"], a, punto_accesso="TEST_B").json()
        assert r["esito"] == "valido" and r["punto_accesso"] == "TEST_B" and r["stats"]["presenti"] == 1
        r = ck(oper, tev["id"], a).json()
        assert r["esito"] == "gia_utilizzato" and r["messaggio"] == "Invito già utilizzato"
        evs = next(e for e in oper.get(f"{API}/checkin/events").json() if e["id"] == tev["id"])
        assert evs["punti_accesso"] == ["TEST_A", "TEST_B"] and evs["checkout_attivo"] is True

    def test_checkout_and_reentry(self, oper, tev, admin):
        a, b = tev["invs"][0]["alt_code"], tev["invs"][1]["alt_code"]
        r = ck(oper, tev["id"], a, modalita="uscita").json()
        assert r["esito"] == "uscita_registrata" and r["messaggio"] == "Uscita registrata" and r["stats"]["presenti"] == 0
        assert r["stats"]["entrati"] == 1
        assert ck(oper, tev["id"], a, modalita="uscita").json()["messaggio"] == "Uscita già registrata"
        assert ck(oper, tev["id"], b, modalita="uscita").json()["messaggio"] == "Nessun ingresso registrato"
        r = ck(oper, tev["id"], a, punto_accesso="TEST_A").json()
        assert r["esito"] == "valido" and r.get("accesso_ripetuto") is True and r["stats"]["presenti"] == 1
        evs = admin.get(f"{API}/contacts/{tev['contacts'][0]['id']}/events").json()
        row = next(x for x in evs if x["event_id"] == tev["id"])
        assert [x["tipo"] for x in row["accessi"]] == ["primo_accesso", "accesso_ripetuto"]
        assert row["accessi"][0]["uscita_at"] and row["accessi"][0]["punto"] == "TEST_B" and row["accessi"][1]["punto"] == "TEST_A"
        assert ck(oper, tev["id"], a).json()["esito"] == "gia_utilizzato"

    def test_checkout_disabled_event(self, oper, admin):
        opd = next(e for e in admin.get(f"{API}/events").json() if e["codice"].startswith("OPD-"))
        r = ck(oper, opd["id"], "FEDE2026", modalita="uscita")
        assert r.status_code == 422 and r.json()["detail"] == "Check-out non attivo per questo evento"

    def test_block_unblock(self, admin, oper, tev):
        inv = tev["invs"][2]
        r = admin.post(f"{API}/invitations/{inv['id']}/blocca", json={"motivo": "TEST_ motivo"})
        assert r.status_code == 200 and r.json()["bloccato"] is True
        r = ck(oper, tev["id"], inv["alt_code"]).json()
        assert r["esito"] == "non_autorizzato" and r["messaggio"] == "Partecipante non autorizzato"
        assert admin.post(f"{API}/invitations/{inv['id']}/sblocca").json()["bloccato"] is False
        assert ck(oper, tev["id"], inv["alt_code"]).json()["esito"] == "valido"

    def test_seeded_bloc_scan(self, oper):
        r = ck(oper, S["sfi"], "BLOC2027").json()
        assert r["esito"] == "non_autorizzato"


# --- Fuori lista ---
class TestFuoriLista:
    def test_unauthorized_403(self, oper, tev):
        r = oper.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": "TEST_X", "telefono": "3331112222"})
        assert r.status_code == 403

    def test_validation_and_409(self, acco, tev):
        r = acco.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": ""})
        assert r.status_code == 422 and {"nome", "contatto"} <= set(r.json()["detail"]["fields"])
        r = acco.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": "X", "email": tev["contacts"][1]["email"]})
        assert r.status_code == 409 and r.json()["detail"] == "Ospite già presente nella lista invitati: usa la ricerca per nome"

    def test_existing_and_new_contact(self, admin, acco, tev):
        c4 = mk_contact(admin, email=f"test_{RUN}_x@example.com")
        r = acco.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": "Other", "email": c4["email"].upper(),
                                                          "accompagnatori": 1, "nota": "TEST_ nota fl", "punto_accesso": "TEST_B"})
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["contatto_creato"] is False and d["contact_id"] == c4["id"] and d["fuori_lista"] and d["punto_accesso"] == "TEST_B"
        tel = f"+39 345 {int(RUN, 16) % 10000000:07d}"
        r = acco.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": "TEST_New", "cognome": f"TEST_FL{RUN}", "telefono": tel})
        assert r.status_code == 200, r.text
        d2 = r.json()
        CREATED["contacts"].append(d2["contact_id"])
        assert d2["contatto_creato"] is True
        c = admin.get(f"{API}/contacts/{d2['contact_id']}").json()
        assert c["fonte"] == "manuale"
        row = next(x for x in admin.get(f"{API}/contacts/{d2['contact_id']}/events").json() if x["event_id"] == tev["id"])
        assert row["fuori_lista"] is True and row["stato"] == "entrato"
        assert acco.post(f"{API}/checkin/fuori-lista", json={"event_id": tev["id"], "nome": "TEST_New", "telefono": tel}).status_code == 409


# --- Notes / anomalies / live ---
class TestNotesLive:
    def test_note_anomaly(self, oper, admin, tev):
        inv = tev["invs"][0]
        assert oper.post(f"{API}/checkin/note", json={"invitation_id": inv["id"], "testo": "  "}).status_code == 422
        r = oper.post(f"{API}/checkin/note", json={"invitation_id": inv["id"], "testo": "TEST_ nota operatore"})
        assert r.status_code == 200 and r.json()["note_checkin"][-1]["testo"] == "TEST_ nota operatore"
        assert oper.post(f"{API}/checkin/anomalie", json={"event_id": tev["id"], "tipo": "altro", "testo": ""}).status_code == 422
        assert oper.post(f"{API}/checkin/anomalie", json={"event_id": tev["id"], "tipo": "xx"}).status_code == 422
        r = oper.post(f"{API}/checkin/anomalie", json={"event_id": tev["id"], "invitation_id": inv["id"], "tipo": "persona_diversa", "testo": "TEST_ an"})
        assert r.status_code == 200 and r.json()["tipo_label"] == "Persona diversa"
        lst = admin.get(f"{API}/events/{tev['id']}/anomalie").json()
        assert lst[0]["testo"] == "TEST_ an" and lst[0]["operatore"] and lst[0]["at"] and lst[0]["ospite"].startswith("TEST_N")
        row = next(x for x in admin.get(f"{API}/contacts/{tev['contacts'][0]['id']}/events").json() if x["event_id"] == tev["id"])
        assert row["note_checkin"][-1]["testo"] == "TEST_ nota operatore"
        seeded = admin.get(f"{API}/events/{S['sfi']}/anomalie").json()
        assert any(a["tipo_label"] == "QR illeggibile" and a["ospite"] == "Chiara De Luca" for a in seeded)

    def test_live(self, admin, tev):
        r = admin.get(f"{API}/events/{tev['id']}/live")
        assert r.status_code == 200
        d = r.json()
        assert {"entrati", "confermati", "presenti", "sessioni", "ultimi_arrivi"} <= set(d)
        assert d["entrati"] == 4 and d["presenti"] == 4
        txt = r.text.lower()
        assert "@example.com" not in txt and "telefono" not in txt and "note" not in txt
        assert d["ultimi_arrivi"][0]["nome"].endswith(".")


# --- Report / follow-up / export ---
class TestReport:
    def test_report_counters(self, admin, tev):
        c = admin.get(f"{API}/events/{tev['id']}/report").json()["counters"]
        # 3 invited (c0,c2 entered; c1 never) + 2 fuori lista
        assert c["invitati"] == 3 and c["entrati"] == 4 and c["fuori_lista"] == 2 and c["confermati"] == 2
        assert c["mancata_partecipazione"] == 0 and c["tasso_partecipazione"] == 100.0 and c["presenti"] == 4

    def test_seed_sfi_report(self, admin):
        r = admin.get(f"{API}/events/{S['sfi']}/report").json()
        c = r["counters"]
        assert (c["invitati"], c["confermati"], c["fuori_lista"], c["annullati"]) == (8, 3, 1, 1)
        assert set(r["breakdown"]) == {"sede", "sessione", "canale", "fonte"}

    def test_segment_followup_and_crud(self, admin, tev):
        r = admin.post(f"{API}/events/{tev['id']}/followup", json={"segmento": "fuori_lista", "tipo": "chiamata"})
        assert r.status_code == 200 and r.json()["creati"] == 2 and r.json()["message"] == "Creati 2 follow-up"
        r = admin.post(f"{API}/events/{tev['id']}/followup", json={"segmento": "entrati", "tipo": "chiamata"}).json()
        assert r["creati"] == 2 and r["saltati"] == 2 and "2 già presenti" in r["message"]
        assert admin.post(f"{API}/events/{tev['id']}/followup", json={"segmento": "xx"}).status_code == 422
        lst = admin.get(f"{API}/followups", params={"event_id": tev["id"], "stato": "da_contattare"}).json()
        assert len(lst) == 4 and all(f["evento_codice"] == tev["codice"] for f in lst)
        cid = tev["contacts"][0]["id"]
        r = admin.post(f"{API}/followups", json={"contact_id": cid, "event_id": tev["id"], "tipo": "appuntamento", "data": "2027-06-01",
                                                 "esito": "TEST_ es", "nota": "TEST_ n", "stato": "da_contattare"})
        assert r.status_code == 200, r.text
        fid = r.json()["id"]
        r = admin.patch(f"{API}/followups/{fid}", json={"stato": "fatto", "esito": "TEST_ done"}).json()
        assert r["stato"] == "fatto" and r["stato_label"] == "Fatto" and r["esito"] == "TEST_ done"
        assert any(f["id"] == fid for f in admin.get(f"{API}/followups", params={"tipo": "appuntamento", "stato": "fatto"}).json())
        row = next(x for x in admin.get(f"{API}/contacts/{cid}/events").json() if x["event_id"] == tev["id"])
        assert any(f["id"] == fid for f in row["followups"])
        assert admin.post(f"{API}/followups", json={"contact_id": cid, "tipo": "zzz"}).status_code == 422

    def test_export_xlsx(self, admin, tev):
        r = admin.get(f"{API}/events/{tev['id']}/export.xlsx")
        assert r.status_code == 200 and f'{tev["codice"]}-report.xlsx' in r.headers["content-disposition"]
        wb = load_workbook(io.BytesIO(r.content))
        assert wb.sheetnames == ["Invitati", "Presenze", "Riepilogo"]
        inv = [list(x) for x in wb["Invitati"].iter_rows(values_only=True)]
        assert inv[0] == ["Nome", "Cognome", "Email", "Telefono", "Sede", "Sessione", "Canale", "Data invio", "Stato", "Accompagnatori",
                          "Codice", "Fuori lista", "Bloccato"]
        assert len(inv) == 6 and sum(1 for x in inv[1:] if x[11] == "Sì") == 2
        pres = list(wb["Presenze"].iter_rows(values_only=True))
        assert len(pres) == 1 + 5  # c0 has 2 accessi, c2 1, 2 fuori lista
        riep = {x[0]: x[1] for x in wb["Riepilogo"].iter_rows(values_only=True)}
        assert riep["Invitati"] == 3 and riep["Entrati"] == 4 and riep["Fuori lista"] == 2
