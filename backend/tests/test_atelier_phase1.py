# Atelier Signore Phase 1 regression: auth/roles, contacts+import, events, invitations, landing, check-in
import io
import os
import uuid
import threading

import openpyxl
import pytest
import requests
from bson import ObjectId
from pymongo import MongoClient


def _env(path, key):
    for line in open(path):
        if line.startswith(key + "="):
            return line.split("=", 1)[1].strip().strip('"')


BASE_URL = (os.environ.get("REACT_APP_BACKEND_URL") or _env("/app/frontend/.env", "REACT_APP_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api"
MDB = MongoClient(_env("/app/backend/.env", "MONGO_URL"))[_env("/app/backend/.env", "DB_NAME")]
ADMIN = ("admin@ateliersignore.it", "Atelier2026!")
OPER = ("ingresso@ateliersignore.it", "Ingresso2026!")
RUN = uuid.uuid4().hex[:6]
CREATED = {"contacts": [], "events": []}


def _login(email, pwd):
    r = requests.post(f"{API}/auth/login", json={"email": email, "password": pwd})
    assert r.status_code == 200, r.text
    return r.json()["token"]


@pytest.fixture(scope="session")
def admin():
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {_login(*ADMIN)}"
    return s


@pytest.fixture(scope="session")
def oper():
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {_login(*OPER)}"
    s.headers["User-Agent"] = "TEST_UA_Operatore"
    return s


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    ev_ids = CREATED["events"]
    MDB.invitations.delete_many({"event_id": {"$in": ev_ids}})
    MDB.checkin_logs.delete_many({"event_id": {"$in": ev_ids}})
    MDB.events.delete_many({"_id": {"$in": [ObjectId(i) for i in ev_ids]}})
    MDB.contacts.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["contacts"]]}})
    MDB.login_attempts.delete_many({"identifier": {"$regex": f"^test_{RUN}"}})


def mk_contact(admin, **kw):
    body = {"nome": "TEST_Nome", "cognome": f"TEST_Cognome{RUN}", "tipo": "lead", "sede": "Salerno", **kw}
    r = admin.post(f"{API}/contacts", json=body)
    assert r.status_code == 200, r.text
    CREATED["contacts"].append(r.json()["id"])
    return r.json()


def mk_event(admin, **kw):
    body = {"nome": f"TEST_Evento {RUN}", "sede": "Salerno", "data_inizio": "2027-05-10T18:00", "tipologia": "sfilata",
            "stato": "evento_aperto", **kw}
    r = admin.post(f"{API}/events", json=body)
    assert r.status_code == 200, r.text
    CREATED["events"].append(r.json()["id"])
    return r.json()


def invite(admin, ev_id, cids):
    r = admin.post(f"{API}/events/{ev_id}/invitations", json={"contact_ids": cids})
    assert r.status_code == 200, r.text
    invs = admin.get(f"{API}/events/{ev_id}/invitations").json()
    return {i["contact_id"]: i for i in invs}


# --- Auth & roles ---
class TestAuth:
    def test_admin_login(self):
        r = requests.post(f"{API}/auth/login", json={"email": ADMIN[0], "password": ADMIN[1]})
        assert r.status_code == 200 and r.json()["user"]["role"] == "admin"

    def test_operatore_login(self):
        r = requests.post(f"{API}/auth/login", json={"email": OPER[0], "password": OPER[1]})
        assert r.status_code == 200 and r.json()["user"]["role"] == "operatore"

    def test_wrong_password_and_lockout(self):
        email = f"test_{RUN}_lock@example.com"
        codes = []
        for _ in range(6):
            r = requests.post(f"{API}/auth/login", json={"email": email, "password": "x"})
            codes.append(r.status_code)
        assert codes[:5] == [401] * 5 and codes[5] == 429
        r = requests.post(f"{API}/auth/login", json={"email": f"test_{RUN}_x@example.com", "password": "x"})
        assert r.json()["detail"] == "Credenziali non valide"

    def test_bcrypt_hash(self):
        u = MDB.users.find_one({"email": ADMIN[0]})
        assert u["password_hash"].startswith("$2b$")

    @pytest.mark.parametrize("path", ["/contacts", "/events", "/contacts/meta"])
    def test_operatore_forbidden(self, oper, path):
        assert oper.get(f"{API}{path}").status_code == 403

    @pytest.mark.parametrize("path", ["/contacts", "/events", "/checkin/events", "/auth/me"])
    def test_anonymous_401(self, path):
        assert requests.get(f"{API}{path}").status_code == 401

    def test_operatore_checkin_events(self, oper):
        r = oper.get(f"{API}/checkin/events")
        assert r.status_code == 200 and any(e["codice"] == "SFI-2027-01" for e in r.json())

    def test_openapi(self):
        r = requests.get(f"{API}/openapi.json")
        assert r.status_code == 200 and "paths" in r.json()


# --- Contacts & import ---
class TestContacts:
    def test_name_only_rejected(self, admin):
        r = admin.post(f"{API}/contacts", json={"nome": "TEST_Solo"})
        assert r.status_code == 422 and r.json()["detail"] == "Inserisci almeno email o telefono"

    def test_create_search_filter(self, admin):
        c = mk_contact(admin, email=f"test_{RUN}_a@example.com", cognome=f"TESTSurn{RUN}", tipo="lead", sede="Roma")
        assert admin.get(f"{API}/contacts/{c['id']}").json()["email"] == f"test_{RUN}_a@example.com"
        res = admin.get(f"{API}/contacts", params={"q": f"TESTSurn{RUN}"}).json()
        assert [x["id"] for x in res] == [c["id"]]
        assert any(x["id"] == c["id"] for x in admin.get(f"{API}/contacts", params={"tipo": "lead", "sede": "Roma"}).json())
        assert not any(x["id"] == c["id"] for x in admin.get(f"{API}/contacts", params={"tipo": "cliente"}).json())

    def _track(self, emails):
        for d in MDB.contacts.find({"email": {"$in": emails}}):
            CREATED["contacts"].append(str(d["_id"]))

    def test_import_csv(self, admin):
        emails = [f"test_{RUN}_csv{i}@example.com" for i in range(4)]
        lines = ["nome,cognome,email,telefono,tipo,sede"] + [f"TEST_C{i},TEST_Imp,{e},,lead,Napoli" for i, e in enumerate(emails)]
        lines.append("Dup,Dup,delivered+giulia@resend.dev,,cliente,Salerno")
        r = admin.post(f"{API}/contacts/import", files={"file": ("c.csv", "\n".join(lines).encode(), "text/csv")})
        self._track(emails)
        assert r.status_code == 200 and r.json()["message"] == "Importati 4 contatti, 1 duplicati saltati", r.text

    def test_import_xlsx(self, admin):
        emails = [f"test_{RUN}_xl{i}@example.com" for i in range(4)]
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.append(["Nome", "Cognome", "Email", "Telefono"])
        for i, e in enumerate(emails):
            ws.append([f"TEST_X{i}", "TEST_Xls", e, None])
        ws.append(["Dup", "Dup", "delivered+giulia@resend.dev", None])
        buf = io.BytesIO()
        wb.save(buf)
        r = admin.post(f"{API}/contacts/import", files={"file": ("c.xlsx", buf.getvalue(),
                       "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")})
        self._track(emails)
        assert r.status_code == 200 and r.json()["message"] == "Importati 4 contatti, 1 duplicati saltati", r.text


# --- Events ---
class TestEvents:
    def test_create_auto_code_default_stato(self, admin):
        body = {"nome": f"TEST_Ev {RUN}", "sede": "Napoli", "data_inizio": "2027-03-01T18:00", "tipologia": "open_day"}
        r = admin.post(f"{API}/events", json=body)
        assert r.status_code == 200, r.text
        ev = r.json()
        CREATED["events"].append(ev["id"])
        assert ev["codice"].startswith("OPD-2027-") and ev["stato"] == "in_preparazione"

    def test_end_before_start(self, admin):
        r = admin.post(f"{API}/events", json={"nome": "TEST_bad", "sede": "X", "data_inizio": "2027-03-02T18:00",
                                               "data_fine": "2027-03-01T18:00", "tipologia": "sfilata"})
        assert r.status_code == 422 and "data_fine" in r.json()["detail"]["fields"]

    def test_missing_required(self, admin):
        r = admin.post(f"{API}/events", json={"nome": "", "sede": "", "tipologia": "sfilata"})
        assert r.status_code == 422
        assert {"nome", "sede", "data_inizio"} <= set(r.json()["detail"]["fields"])

    def test_stato_changes_persist(self, admin):
        ev = mk_event(admin)
        for s in ["in_preparazione", "inviti_programmati", "evento_aperto", "evento_concluso", "evento_annullato", "evento_archiviato"]:
            assert admin.patch(f"{API}/events/{ev['id']}/stato", json={"stato": s}).status_code == 200
            assert admin.get(f"{API}/events/{ev['id']}").json()["stato"] == s

    def test_cover_upload(self, admin):
        ev = mk_event(admin)
        from PIL import Image
        buf = io.BytesIO()
        Image.new("RGB", (40, 30), (200, 180, 150)).save(buf, "PNG")
        r = admin.post(f"{API}/events/{ev['id']}/cover", files={"file": ("c.png", buf.getvalue(), "image/png")})
        assert r.status_code == 200, r.text
        url = r.json()["cover_url"]
        f = requests.get(f"{BASE_URL}{url}")
        assert f.status_code == 200 and f.headers["content-type"].startswith("image/")
        path = url.replace("/api/files/", "")
        MDB.files.update_one({"storage_path": path}, {"$set": {"is_deleted": True}})


# --- Invitations: add, send email, whatsapp ---
class TestInvitations:
    def test_add_send_flow(self, admin):
        ev = mk_event(admin)
        a = mk_contact(admin, email="delivered+test@resend.dev", telefono="333 9990001", nome="TEST_A")
        b = mk_contact(admin, telefono="333 9990002", nome="TEST_NoMail")
        c = mk_contact(admin, email=f"test_{RUN}_nophone@example.com", nome="TEST_NoPhone")
        r = admin.post(f"{API}/events/{ev['id']}/invitations", json={"contact_ids": [a["id"], b["id"]]})
        assert r.json()["creati"] == 2
        r = admin.post(f"{API}/events/{ev['id']}/invitations", json={"contact_ids": [a["id"], c["id"]]})
        assert r.json()["creati"] == 1 and r.json()["esclusi_message"] == "1 già invitati esclusi"
        cands = admin.get(f"{API}/events/{ev['id']}/candidates", params={"sede": "Salerno"}).json()
        assert all(x["sede"] == "Salerno" for x in cands) and any(x["id"] == a["id"] and x["gia_invitato"] for x in cands)
        invs = {i["contact_id"]: i for i in admin.get(f"{API}/events/{ev['id']}/invitations").json()}
        assert all(i["stato"] == "da_inviare" for i in invs.values())
        ia, ib, ic = invs[a["id"]], invs[b["id"]], invs[c["id"]]
        r = admin.post(f"{API}/invitations/send-email", json={"invitation_ids": [ia["id"]]}).json()
        inv = r["results"][0]["invitation"]
        assert r["inviati"] == 1 and inv["stato"] == "inviato" and inv["canale"] == "email" and inv["data_invio"], r
        r = admin.post(f"{API}/invitations/send-email", json={"invitation_ids": [ib["id"]]}).json()
        inv = r["results"][0]["invitation"]
        assert inv["stato"] == "errore" and inv["errore_motivo"] == "Email mancante"
        assert ib["whatsapp_url"].startswith("https://wa.me/393339990002?text=") and f"/invito/{ib['token']}" in ib["whatsapp_url"]
        r = admin.post(f"{API}/invitations/{ib['id']}/whatsapp")
        assert r.status_code == 200 and r.json()["invitation"]["canale"] == "whatsapp" and r.json()["invitation"]["stato"] == "inviato"
        assert ic["whatsapp_url"] is None
        r = admin.post(f"{API}/invitations/{ic['id']}/whatsapp")
        assert r.status_code == 422 and r.json()["detail"] == "Telefono mancante"


# --- Public landing ---
class TestLanding:
    def test_confirm_qr_cancel(self, admin):
        ev = mk_event(admin)
        a = mk_contact(admin, email=f"test_{RUN}_l1@example.com")
        inv = invite(admin, ev["id"], [a["id"]])[a["id"]]
        t = inv["token"]
        d = requests.get(f"{API}/public/invitations/{t}").json()
        assert d["evento"]["nome"] == ev["nome"] and d["can_confirm"] and d["show_pass"] is False  # phase2: alt_code now always returned (see report)
        r = requests.post(f"{API}/public/invitations/{t}/confirm", json={"accompagnatori": 2})
        assert r.status_code == 200 and r.json()["stato"] == "confermato" and r.json()["alt_code"] == inv["alt_code"]
        assert admin.get(f"{API}/events/{ev['id']}").json()["counters"]["confermati"] == 1
        png = requests.get(f"{BASE_URL}{r.json()['qr_url']}")
        assert png.headers["content-type"] == "image/png"
        import zxingcpp
        from PIL import Image
        res = zxingcpp.read_barcodes(Image.open(io.BytesIO(png.content)))
        assert res and res[0].text == f"{BASE_URL}/atelier-signore/invito/{t}", res[0].text if res else None
        r = requests.post(f"{API}/public/invitations/{t}/cancel")
        assert r.json()["stato"] == "annullato"
        assert admin.get(f"{API}/events/{ev['id']}").json()["counters"]["annullati"] == 1

    def test_capacity(self, admin):
        ev = mk_event(admin, max_partecipanti=3)
        a = mk_contact(admin, email=f"test_{RUN}_cap1@example.com")
        b = mk_contact(admin, email=f"test_{RUN}_cap2@example.com")
        invs = invite(admin, ev["id"], [a["id"], b["id"]])
        assert requests.post(f"{API}/public/invitations/{invs[a['id']]['token']}/confirm", json={"accompagnatori": 2}).status_code == 200
        r = requests.post(f"{API}/public/invitations/{invs[b['id']]['token']}/confirm", json={"accompagnatori": 0})
        det = r.json()["detail"]
        assert r.status_code == 409 and (det if isinstance(det, str) else det["message"]) == "Posti esauriti"

    def test_unknown(self):
        r = requests.get(f"{API}/public/invitations/unknown")
        assert r.status_code == 404 and r.json()["detail"] == "Invito non trovato"

    def test_event_annullato(self, admin):
        ev = mk_event(admin)
        a = mk_contact(admin, email=f"test_{RUN}_ann@example.com")
        t = invite(admin, ev["id"], [a["id"]])[a["id"]]["token"]
        admin.patch(f"{API}/events/{ev['id']}/stato", json={"stato": "evento_annullato"})
        d = requests.get(f"{API}/public/invitations/{t}").json()
        assert d["evento"]["stato_label"] == "Evento annullato" and d["can_confirm"] is False
        assert requests.post(f"{API}/public/invitations/{t}/confirm", json={"accompagnatori": 0}).status_code == 409


# --- Check-in ---
class TestCheckin:
    def test_checkin_outcomes(self, admin, oper):
        ev = mk_event(admin)
        ev2 = mk_event(admin)
        cs = [mk_contact(admin, email=f"test_{RUN}_ck{i}@example.com", cognome=f"TESTCk{RUN}{i}") for i in range(5)]
        invs = invite(admin, ev["id"], [c["id"] for c in cs[:4]])
        other = invite(admin, ev2["id"], [cs[4]["id"]])[cs[4]["id"]]
        i0, i1, i2, i3 = (invs[c["id"]] for c in cs[:4])
        requests.post(f"{API}/public/invitations/{i0['token']}/confirm", json={"accompagnatori": 1})
        requests.post(f"{API}/public/invitations/{i2['token']}/cancel")

        def ck(**kw):
            r = oper.post(f"{API}/checkin", json={"event_id": ev["id"], "metodo": "codice", **kw})
            assert r.status_code == 200, r.text
            return r.json()

        r = ck(valore=i0["alt_code"].lower())
        assert r["esito"] == "valido" and r["messaggio"] == "Accesso autorizzato" and r["accompagnatori"] == 1
        assert {k: r["stats"][k] for k in ("entrati", "confermati")} == {"entrati": 1, "confermati": 1}
        r = ck(valore=i0["alt_code"])
        assert r["esito"] == "gia_utilizzato" and r["messaggio"] == "Invito già utilizzato" and r["entrato_at"]
        assert ck(valore="ZZZZZZZ")["messaggio"] == "Invito non valido"
        assert ck(valore=other["alt_code"])["messaggio"] == "Evento diverso"
        assert ck(valore=i2["alt_code"])["messaggio"] == "Invito annullato"
        # QR path (full URL) for unconfirmed da_inviare invite
        r = ck(valore=f"{BASE_URL}/invito/{i1['token']}", metodo="qr")
        assert r["esito"] == "valido"
        # search + register by id
        res = oper.get(f"{API}/checkin/events/{ev['id']}/search", params={"q": f"TESTCk{RUN}3"}).json()
        assert len(res) == 1 and res[0]["id"] == i3["id"]
        assert ck(invitation_id=i3["id"], metodo="ricerca")["esito"] == "valido"
        logs = list(MDB.checkin_logs.find({"event_id": ev["id"]}))
        assert len(logs) == 7 and all(l["operatore"] and l["user_agent"] == "TEST_UA_Operatore" for l in logs)

    def test_parallel_checkin(self, admin, oper):
        ev = mk_event(admin)
        c = mk_contact(admin, email=f"test_{RUN}_par@example.com")
        inv = invite(admin, ev["id"], [c["id"]])[c["id"]]
        out = []
        tok = oper.headers["Authorization"]

        def go():
            out.append(requests.post(f"{API}/checkin", headers={"Authorization": tok},
                                     json={"event_id": ev["id"], "valore": inv["alt_code"], "metodo": "codice"}).json()["esito"])
        th = [threading.Thread(target=go) for _ in range(2)]
        [t.start() for t in th]
        [t.join() for t in th]
        assert sorted(out) == ["gia_utilizzato", "valido"], out


# --- Contact events history & notes ---
class TestContactEvents:
    def test_history_note_mancata(self, admin, oper):
        ev = mk_event(admin)
        c = mk_contact(admin, email=f"test_{RUN}_hist@example.com")
        inv = invite(admin, ev["id"], [c["id"]])[c["id"]]
        requests.post(f"{API}/public/invitations/{inv['token']}/confirm", json={"accompagnatori": 0})
        r = admin.patch(f"{API}/invitations/{inv['id']}/note", json={"note_operatore": "TEST nota"})
        assert r.status_code == 200
        admin.patch(f"{API}/events/{ev['id']}/stato", json={"stato": "evento_concluso"})
        rows = admin.get(f"{API}/contacts/{c['id']}/events").json()
        assert rows[0]["note_operatore"] == "TEST nota" and rows[0]["mancata_partecipazione"] is True

    def test_seeded_martina(self, admin):
        m = [x for x in admin.get(f"{API}/contacts", params={"q": "Martina Russo"}).json()]
        assert m
        rows = admin.get(f"{API}/contacts/{m[0]['id']}/events").json()
        trk = [r for r in rows if r["codice"] == "TRK-2026-01"]
        assert trk and trk[0]["mancata_partecipazione"] is True
