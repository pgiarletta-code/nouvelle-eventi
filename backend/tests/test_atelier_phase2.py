# Atelier Signore Phase 2 (REQ-44..78): sessions, capacity/Q-9, waitlist, check-in sessions, audience filters/preview,
# clusters, testi, ics, assistenza, dati, tracking, reminders, settings, new contact fields. Uses TEST_ data only.
import io
import os
import threading
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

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
ROME = ZoneInfo("Europe/Rome")
RUN = uuid.uuid4().hex[:6]
CREATED = {"contacts": [], "events": [], "clusters": []}


@pytest.fixture(scope="session")
def admin():
    r = requests.post(f"{API}/auth/login", json={"email": "admin@ateliersignore.it", "password": "Atelier2026!"})
    assert r.status_code == 200
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="session")
def oper():
    r = requests.post(f"{API}/auth/login", json={"email": "ingresso@ateliersignore.it", "password": "Ingresso2026!"})
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    yield
    ev = CREATED["events"]
    MDB.invitations.delete_many({"event_id": {"$in": ev}})
    MDB.checkin_logs.delete_many({"event_id": {"$in": ev}})
    MDB.events.delete_many({"_id": {"$in": [ObjectId(i) for i in ev]}})
    MDB.contacts.delete_many({"_id": {"$in": [ObjectId(i) for i in CREATED["contacts"]]}})
    for c in CREATED["clusters"]:
        MDB.clusters.delete_one({"_id": ObjectId(c)})


def mk_contact(admin, **kw):
    body = {"nome": "TEST_N", "cognome": f"TEST_C{RUN}", "tipo": "lead", "sede": "Salerno", **kw}
    r = admin.post(f"{API}/contacts", json=body)
    assert r.status_code == 200, r.text
    CREATED["contacts"].append(r.json()["id"])
    return r.json()


def mk_event(admin, **kw):
    body = {"nome": f"TEST_Ev {RUN}", "sede": "Salerno", "data_inizio": "2027-05-10T10:00", "data_fine": "2027-05-10T20:00",
            "tipologia": "sfilata", "stato": "evento_aperto", **kw}
    r = admin.post(f"{API}/events", json=body)
    assert r.status_code == 200, r.text
    CREATED["events"].append(r.json()["id"])
    return r.json()


def add_session(admin, ev_id, nome, data, a, b, cap=None, ok=True):
    r = admin.post(f"{API}/events/{ev_id}/sessions", json={"nome": nome, "data": data, "ora_inizio": a, "ora_fine": b, "capienza": cap})
    if ok:
        assert r.status_code == 200, r.text
        return next(s for s in r.json() if s["nome"] == nome)
    return r


def invite(admin, ev_id, cids, **kw):
    r = admin.post(f"{API}/events/{ev_id}/invitations", json={"contact_ids": cids, **kw})
    assert r.status_code == 200, r.text
    return {i["contact_id"]: i for i in admin.get(f"{API}/events/{ev_id}/invitations").json()}


def seeded_event(admin, codice):
    return next(e for e in admin.get(f"{API}/events").json() if e["codice"] == codice)


# --- Sessions validation & landing session choice ---
class TestSessions:
    def test_validation_and_confirm(self, admin):
        ev = mk_event(admin)
        r = add_session(admin, ev["id"], "Bad", "2027-05-10", "15:00", "14:00", ok=False)
        assert r.status_code == 422 and "ora_fine" in r.json()["detail"]["fields"]
        r = add_session(admin, ev["id"], "Out", "2027-05-12", "11:00", "12:00", ok=False)
        assert r.status_code == 422 and "data" in r.json()["detail"]["fields"]
        s1 = add_session(admin, ev["id"], "Mattina", "2027-05-10", "10:00", "13:00", 5)
        add_session(admin, ev["id"], "Pomeriggio", "2027-05-10", "15:00", "18:00", 5)
        assert s1["inizio"].startswith("2027-05-10T08:00")  # Rome CEST -> UTC
        c = mk_contact(admin, email=f"test_{RUN}_s@example.com")
        inv = invite(admin, ev["id"], [c["id"]])[c["id"]]
        r = requests.post(f"{API}/public/invitations/{inv['token']}/confirm", json={"accompagnatori": 0})
        assert r.status_code == 422 and r.json()["detail"]["message"] == "Seleziona una sessione"
        r = requests.post(f"{API}/public/invitations/{inv['token']}/confirm", json={"accompagnatori": 1, "session_id": s1["id"]})
        assert r.status_code == 200 and r.json()["stato"] == "confermato" and "Mattina" in r.json()["sessione"]
        # ICS in UTC
        ics = requests.get(f"{API}/public/invitations/{inv['token']}/calendar.ics")
        assert ics.status_code == 200 and "text/calendar" in ics.headers["content-type"]
        assert "DTSTART:20270510T080000Z" in ics.text and "DTEND:20270510T110000Z" in ics.text


# --- Q-9 atomic capacity: 5 parallel confirms on 1 seat ---
class TestAtomicCapacity:
    def test_q9_parallel(self, admin):
        ev = mk_event(admin)
        s = add_session(admin, ev["id"], "Unica", "2027-05-10", "10:00", "12:00", 1)
        cs = [mk_contact(admin, email=f"test_{RUN}_q{i}@example.com") for i in range(5)]
        invs = invite(admin, ev["id"], [c["id"] for c in cs])
        codes = []

        def go(t):
            codes.append(requests.post(f"{API}/public/invitations/{t}/confirm", json={"accompagnatori": 0, "session_id": s["id"]}).status_code)
        th = [threading.Thread(target=go, args=(i["token"],)) for i in invs.values()]
        [t.start() for t in th]
        [t.join() for t in th]
        assert sorted(codes) == [200, 409, 409, 409, 409], codes
        assert MDB.invitations.count_documents({"event_id": ev["id"], "stato": "confermato"}) == 1


# --- Waitlist: full -> join -> cancel frees -> offer -> expire -> next ---
class TestWaitlist:
    def test_flow(self, admin):
        ev = mk_event(admin)
        s = add_session(admin, ev["id"], "Piena", "2027-05-10", "10:00", "12:00", 2)
        a, b, c = (mk_contact(admin, email=f"delivered+test_{RUN}_w{i}@resend.dev") for i in range(3))
        invs = invite(admin, ev["id"], [a["id"], b["id"], c["id"]])
        ta, tb, tc = (invs[x["id"]]["token"] for x in (a, b, c))
        assert requests.post(f"{API}/public/invitations/{ta}/confirm", json={"accompagnatori": 1, "session_id": s["id"]}).status_code == 200
        r = requests.post(f"{API}/public/invitations/{tb}/confirm", json={"accompagnatori": 0, "session_id": s["id"]})
        assert r.status_code == 409 and r.json()["detail"]["message"] == "Sessione al completo" and r.json()["detail"]["waitlist"]
        rb = requests.post(f"{API}/public/invitations/{tb}/waitlist", json={"accompagnatori": 0, "session_id": s["id"]}).json()
        rc = requests.post(f"{API}/public/invitations/{tc}/waitlist", json={"accompagnatori": 0, "session_id": s["id"]}).json()
        assert rb["stato"] == "in_attesa" and rb["posizione_attesa"] == 1 and rc["posizione_attesa"] == 2
        requests.post(f"{API}/public/invitations/{ta}/cancel")
        wl = admin.get(f"{API}/events/{ev['id']}/waitlist").json()
        assert wl[0]["alt_code"] == invs[b["id"]]["alt_code"] and wl[0]["offerta_attiva"]
        # C also fits (2 seats freed, each needs 1) -> both may get offers
        rb = requests.get(f"{API}/public/invitations/{tb}").json()
        assert rb["offerta_scadenza"]
        doc = MDB.invitations.find_one({"token": tb})
        assert any(x.get("tipo") == "posto_liberato" for x in doc.get("invii", [])), doc.get("invii")
        r = admin.post(f"{API}/invitations/{invs[b['id']]['id']}/simula-scadenza-offerta")
        assert r.status_code == 200
        assert MDB.invitations.find_one({"token": tb})["stato"] == "annullato"
        # C confirms via offer
        r = requests.post(f"{API}/public/invitations/{tc}/confirm", json={"accompagnatori": 0, "session_id": s["id"]})
        assert r.status_code == 200 and r.json()["stato"] == "confermato"

    def test_offer_moves_to_next(self, admin):
        ev = mk_event(admin)
        s = add_session(admin, ev["id"], "Uno", "2027-05-10", "10:00", "12:00", 1)
        a, b, c = (mk_contact(admin, email=f"delivered+test_{RUN}_x{i}@resend.dev") for i in range(3))
        invs = invite(admin, ev["id"], [a["id"], b["id"], c["id"]])
        ta, tb, tc = (invs[x["id"]]["token"] for x in (a, b, c))
        requests.post(f"{API}/public/invitations/{ta}/confirm", json={"session_id": s["id"]})
        requests.post(f"{API}/public/invitations/{tb}/waitlist", json={"session_id": s["id"]})
        requests.post(f"{API}/public/invitations/{tc}/waitlist", json={"session_id": s["id"]})
        requests.post(f"{API}/public/invitations/{ta}/cancel")
        assert requests.get(f"{API}/public/invitations/{tb}").json()["offerta_scadenza"]
        assert not requests.get(f"{API}/public/invitations/{tc}").json()["offerta_scadenza"]
        admin.post(f"{API}/invitations/{invs[b['id']]['id']}/simula-scadenza-offerta")
        dc = requests.get(f"{API}/public/invitations/{tc}").json()
        assert dc["offerta_scadenza"] and dc["posizione_attesa"] == 1


# --- Check-in with sessions: sessione_errata, forza, fuori fascia ---
class TestCheckinSessions:
    def test_sessions(self, admin, oper):
        now = datetime.now(ROME)
        if now.hour < 2 or now.hour >= 18:
            pytest.skip("needs same-day window")
        day = now.date().isoformat()
        h = lambda d: (now + timedelta(hours=d)).strftime("%H:%M")  # noqa: E731
        ev = mk_event(admin, data_inizio=f"{day}T{h(-2)}", data_fine=f"{day}T{h(5.5)}")
        cur = add_session(admin, ev["id"], "Ora", day, h(-1), h(1), 10)
        later = add_session(admin, ev["id"], "Dopo", day, h(2.5), h(4.5), 10)
        a, b = mk_contact(admin, email=f"test_{RUN}_ck1@example.com"), mk_contact(admin, email=f"test_{RUN}_ck2@example.com")
        invs = invite(admin, ev["id"], [a["id"], b["id"]])
        ia, ib = invs[a["id"]], invs[b["id"]]
        requests.post(f"{API}/public/invitations/{ia['token']}/confirm", json={"session_id": later["id"]})
        ck = lambda **kw: oper.post(f"{API}/checkin", json={"event_id": ev["id"], "metodo": "codice", **kw}).json()  # noqa: E731
        r = ck(valore=ia["alt_code"])
        assert r["esito"] == "sessione_errata" and "Dopo" in r["sessione_prenotata"], r
        r = ck(valore=ia["alt_code"], forza=True)
        assert r["esito"] == "valido" and r["autorizzato_manualmente"] is True
        rows = admin.get(f"{API}/contacts/{a['id']}/events").json()
        assert rows[0].get("checkin_autorizzato_manualmente") or rows[0].get("autorizzato_manualmente"), rows[0]
        # move 'Ora' session away -> b booked in 'Dopo', no session active -> fuori fascia valido
        admin.put(f"{API}/events/{ev['id']}/sessions/{cur['id']}", json={"nome": "Ora", "data": day, "ora_inizio": h(1.5), "ora_fine": h(2), "capienza": 10})
        requests.post(f"{API}/public/invitations/{ib['token']}/confirm", json={"session_id": later["id"]})
        r = ck(valore=ib["alt_code"])
        assert r["esito"] == "valido" and r["fuori_fascia"] is True, r

    def test_seeded_codes(self, admin, oper):
        sfi = seeded_event(admin, "SFI-2027-01")
        ck = lambda v: oper.post(f"{API}/checkin", json={"event_id": sfi["id"], "metodo": "codice", "valore": v}).json()  # noqa: E731
        assert ck("ENTR2027")["esito"] == "gia_utilizzato"
        assert ck("TRNK2026")["messaggio"] == "Evento diverso"
        assert ck("ANNU2027")["messaggio"] == "Invito annullato"
        assert ck("QQQQ999")["messaggio"] == "Invito non valido"


# --- Audience filters, preview, clusters ---
class TestAudience:
    def names(self, admin, ev_id, **p):
        return sorted(f"{c['nome']} {c['cognome']}" for c in admin.get(f"{API}/events/{ev_id}/candidates", params=p).json())

    def test_filters(self, admin):
        ev = mk_event(admin)
        trk = seeded_event(admin, "TRK-2026-01")
        assert self.names(admin, ev["id"], evento_precedente=trk["id"]) == ["Chiara De Luca", "Giulia Esposito"]
        for p in ({"nozze_entro": "2027-07-01"}, {"lead_giorni": 30}, {"provincia": "SA"}, {"fascia_valore": "premium"},
                  {"lead_senza_appuntamento": "true"}):
            res = admin.get(f"{API}/events/{ev['id']}/candidates", params=p).json()
            print(p, [f"{c['nome']} {c['cognome']}" for c in res])
            assert res, p
            k, v = next(iter(p.items()))
            if k == "provincia" or k == "fascia_valore":
                assert all(c[k] == v for c in res)
            if k == "nozze_entro":
                assert all(c["data_nozze"] and c["data_nozze"] <= v for c in res)
            if k == "lead_giorni":
                assert all(c["tipo"] == "lead" for c in res)
            if k == "lead_senza_appuntamento":
                assert all(c["tipo"] == "lead" and not c["appuntamento_effettuato"] for c in res)

    def test_preview_sfi_select_all(self, admin):
        sfi = seeded_event(admin, "SFI-2027-01")
        ids = [c["id"] for c in admin.get(f"{API}/events/{sfi['id']}/candidates").json()]
        r = admin.post(f"{API}/events/{sfi['id']}/invitations/preview", json={"contact_ids": ids, "canale": "email"}).json()
        k = r["conteggi"]
        print(k)
        assert k["totale"] == len(ids) and k["duplicati"] >= 1 and k["gia_invitati"] >= 6 and k["senza_consenso"] >= 1
        dup = [x for x in r["contatti"] if x["duplicato_di"]]
        assert any(x["nome"] == "Giulia" for x in dup)

    def test_add_with_exclusions_and_cluster(self, admin):
        ev = mk_event(admin)
        s = add_session(admin, ev["id"], "S1", "2027-05-10", "10:00", "12:00")
        ok = mk_contact(admin, email=f"test_{RUN}_ok@example.com", consenso_newsletter=True, provincia="SA")
        no = mk_contact(admin, email=f"test_{RUN}_no@example.com", consenso_newsletter=False, provincia="SA")
        r = admin.post(f"{API}/events/{ev['id']}/invitations", json={"contact_ids": [ok["id"], no["id"]], "canale_preferito": "whatsapp",
                                                                   "session_id": s["id"], "escludi_senza_consenso": False})
        r = admin.post(f"{API}/events/{ev['id']}/invitations/preview", json={"contact_ids": [ok["id"], no["id"]]}).json()
        assert r["conteggi"]["gia_invitati"] == 2
        ev2 = mk_event(admin)
        r = admin.post(f"{API}/events/{ev2['id']}/invitations", json={"contact_ids": [ok["id"], no["id"]], "canale_preferito": "email",
                                                                    "session_id": None, "escludi_senza_consenso": True}).json()
        assert r["creati"] == 1 and r["senza_consenso"] == 1
        inv = admin.get(f"{API}/events/{ev['id']}/invitations").json()
        d = admin.get(f"{API}/invitations/{inv[0]['id']}").json()
        assert d["session_id"] == s["id"] and d["canale_preferito"] == "whatsapp" and d["sessione"]
        # cluster save/list
        r = admin.post(f"{API}/clusters", json={"nome": f"TEST_Cluster {RUN}", "filtri": {"provincia": "SA", "fascia_valore": "premium"}})
        assert r.status_code == 200, r.text
        CREATED["clusters"].append(r.json()["id"])
        assert any(c["id"] == r.json()["id"] for c in admin.get(f"{API}/clusters").json())


# --- Testi invito + anteprima + whatsapp_url ---
class TestTesti:
    def test_custom_texts(self, admin):
        ev = mk_event(admin)
        s = add_session(admin, ev["id"], "Aperitivo", "2027-05-10", "18:00", "19:00")
        c = mk_contact(admin, nome="TEST_Ada", telefono="333 4440001", email=f"test_{RUN}_t@example.com")
        invite(admin, ev["id"], [c["id"]], session_id=s["id"])
        r = admin.put(f"{API}/events/{ev['id']}/testi", json={"whatsapp": "Ciao {nome}, ti aspettiamo: {sessione} XYZWA", "email_oggetto": "Per {nome} XYZOGG",
                                                             "email_intestazione": "", "email_corpo": "Corpo {nome} {sessione} XYZBODY", "email_condizioni": "", "landing": ""})
        assert r.status_code == 200
        a = admin.get(f"{API}/events/{ev['id']}/anteprima").json()
        assert "TEST_Ada" in a["whatsapp"] and "Aperitivo" in a["whatsapp"] and "XYZWA" in a["whatsapp"]
        assert "XYZOGG" in a["email_oggetto"] and "XYZBODY" in a["email_html"] and "Aperitivo" in a["email_html"]
        inv = admin.get(f"{API}/events/{ev['id']}/invitations").json()[0]
        from urllib.parse import unquote
        assert "XYZWA" in unquote(inv["whatsapp_url"]) and "TEST_Ada" in unquote(inv["whatsapp_url"])


# --- Public extras: assistenza, dati, tracking, unsubscribe, webhook ---
class TestPublicExtras:
    def test_extras(self, admin):
        ev = mk_event(admin)
        c = mk_contact(admin, email=f"test_{RUN}_p@example.com", telefono="333 1112223", consenso_newsletter=True)
        inv = invite(admin, ev["id"], [c["id"]])[c["id"]]
        t = inv["token"]
        r = requests.post(f"{API}/public/invitations/{t}/assistenza", json={"messaggio": "TEST aiuto parcheggio"})
        assert r.status_code == 200 and r.json()["assistenza"][0]["messaggio"] == "TEST aiuto parcheggio"
        assert requests.post(f"{API}/public/invitations/{t}/assistenza", json={"messaggio": "  "}).status_code == 422
        d = admin.get(f"{API}/invitations/{inv['id']}").json()
        assert d["richieste_assistenza"][0]["gestita"] is False
        assert admin.patch(f"{API}/invitations/{inv['id']}/assistenza/0", json={"gestita": True}).status_code == 200
        assert admin.get(f"{API}/invitations/{inv['id']}").json()["richieste_assistenza"][0]["gestita"] is True
        r = requests.post(f"{API}/public/invitations/{t}/dati", json={"telefono": "333 9998887"})
        assert r.status_code == 200 and r.json()["modifiche"] == 1
        cd = admin.get(f"{API}/contacts/{c['id']}").json()
        assert cd["telefono"] == "333 9998887" and cd["modifiche"][-1]["campo"] == "telefono"
        assert requests.post(f"{API}/public/invitations/{t}/dati", json={"telefono": "12"}).status_code == 422
        # tracking
        g = requests.get(f"{API}/t/o/{t}.gif")
        assert g.status_code == 200 and g.headers["content-type"] == "image/gif"
        r = requests.get(f"{API}/t/c/{t}", allow_redirects=False)
        assert r.status_code == 302 and r.headers["location"].endswith(f"/invito/{t}")
        assert requests.get(f"{API}/public/unsubscribe/{t}").json()["iscritto"] is True
        assert requests.post(f"{API}/public/unsubscribe/{t}").status_code == 200
        assert admin.get(f"{API}/contacts/{c['id']}").json()["consenso_newsletter"] is False
        ts = admin.get(f"{API}/invitations/{inv['id']}").json()["tracking_summary"]
        assert ts["apertura"]["conteggio"] == 0 and ts["click"]["conteggio"] == 1 and ts["disiscrizione"]["prima"]  # opens ignored if never emailed
        assert ts["consegna"]["disponibile"] is False and ts["bounce"]["disponibile"] is False
        assert requests.post(f"{API}/webhooks/email", json={"type": "email.delivered"}).status_code == 503
        assert requests.post(f"{API}/public/unsubscribe/badtoken").status_code == 404


# --- Reminders idempotent + job skip when disabled ---
class TestReminders:
    def test_reminders(self, admin):
        tomorrow = (datetime.now(ROME) + timedelta(days=1)).date().isoformat()
        ev = mk_event(admin, data_inizio=f"{tomorrow}T10:00", data_fine=f"{tomorrow}T18:00")
        a = mk_contact(admin, email=f"delivered+test_{RUN}_r@resend.dev")
        b = mk_contact(admin, telefono="333 7770001")
        invs = invite(admin, ev["id"], [a["id"], b["id"]])
        for x in invs.values():
            requests.post(f"{API}/public/invitations/{x['token']}/confirm", json={})
        r1 = admin.post(f"{API}/events/{ev['id']}/promemoria/invia").json()
        assert r1["inviati"] == 1 and r1["senza_email"] == 1, r1
        r2 = admin.post(f"{API}/events/{ev['id']}/promemoria/invia").json()
        assert r2["inviati"] == 0 and r2["gia_inviati"] == 1, r2
        assert admin.patch(f"{API}/events/{ev['id']}/promemoria", json={"attivo": False}).status_code == 200
        # avoid sending real reminders to seeded events (e.g. OPD) during the job run: disable them temporarily
        others = {str(e["_id"]): e.get("promemoria_attivo", True) for e in MDB.events.find({"_id": {"$ne": ObjectId(ev["id"])}})}
        MDB.events.update_many({"_id": {"$in": [ObjectId(i) for i in others]}}, {"$set": {"promemoria_attivo": False}})
        try:
            res = admin.post(f"{API}/admin/jobs/promemoria").json()["risultati"]
        finally:
            for i, v in others.items():
                MDB.events.update_one({"_id": ObjectId(i)}, {"$set": {"promemoria_attivo": v}})
        mine = [x for x in res if x["event_id"] == ev["id"]]
        assert mine and mine[0]["saltato"] is True
        # restore: seeded OPD may have been processed by job -> report only
        print("job results:", res)


# --- Settings ---
class TestSettings:
    def test_settings(self, admin):
        orig = admin.get(f"{API}/settings").json()
        try:
            r = admin.put(f"{API}/settings", json={"sender_name": "TEST_Sender", "privacy_text": "TEST privacy testo"})
            assert r.status_code == 200
            assert requests.get(f"{API}/public/settings").json().get("privacy_text") == "TEST privacy testo"
            tr = {x["tipo"]: x["disponibile"] for x in admin.get(f"{API}/settings").json()["tracking"]}
            assert tr == {"consegna": False, "apertura": True, "click": True, "bounce": False, "reclamo": False, "disiscrizione": True}
            from PIL import Image
            buf = io.BytesIO()
            Image.new("RGBA", (490, 100), (200, 0, 0, 255)).save(buf, "PNG")
            h = {"Authorization": admin.headers["Authorization"]}
            r = requests.post(f"{API}/settings/logo", headers=h, files={"file": ("logo.png", buf.getvalue(), "image/png")})
            assert r.status_code == 200 and r.json()["logo_personalizzato"] is True, r.text
            bad = requests.post(f"{API}/settings/logo", headers=h, files={"file": ("x.txt", b"hi", "text/plain")})
            assert bad.status_code == 422
            r = admin.delete(f"{API}/settings/logo")
            assert r.status_code == 200 and r.json()["logo_personalizzato"] is False
        finally:
            admin.put(f"{API}/settings", json={"sender_name": orig.get("sender_name"), "privacy_text": orig.get("privacy_text")})


# --- Contacts new fields ---
class TestContactFields:
    def test_fields_and_import(self, admin):
        c = mk_contact(admin, email=f"test_{RUN}_f@example.com", provincia="SA", regione="Campania", campagna_meta="TEST camp",
                       collezione_interesse="Sposa 2027", appuntamento_effettuato=True, data_appuntamento="2026-12-01",
                       fascia_valore="alta", data_acquisizione="2026-11-01")
        d = admin.get(f"{API}/contacts/{c['id']}").json()
        assert (d["provincia"], d["regione"], d["fascia_valore"], d["appuntamento_effettuato"], d["data_acquisizione"]) == ("SA", "Campania", "alta", True, "2026-11-01")
        csv = ("nome,cognome,email,telefono,tipo,sede,provincia,regione,campagna_meta,collezione_interesse,appuntamento,data_appuntamento,fascia_valore,data_acquisizione\n"
               f"TEST_Imp,Imp{RUN},test_{RUN}_imp@example.com,3335550001,lead,Salerno,NA,Campania,Camp X,Cerimonia,si,2026-12-05,media,2026-11-10\n")
        h = {"Authorization": admin.headers["Authorization"]}
        r = requests.post(f"{API}/contacts/import", headers=h, files={"file": ("c.csv", csv.encode(), "text/csv")})
        print(r.text[:400])
        assert r.status_code == 200
        doc = MDB.contacts.find_one({"email": f"test_{RUN}_imp@example.com"})
        assert doc
        CREATED["contacts"].append(str(doc["_id"]))
        assert doc["provincia"] == "NA" and doc["fascia_valore"] == "media" and doc["data_acquisizione"] == "2026-11-10"
        assert doc["appuntamento_effettuato"] is True and doc["collezione_interesse"] == "Cerimonia", doc
