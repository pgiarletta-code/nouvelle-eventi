import logging
import os
from datetime import datetime, timedelta, timezone

import requests

from core import ROME, db, hash_password, new_token, normalize_phone, now_iso
from models import Contact, Event, Invitation
from storage import APP_NAME, put_object

logger = logging.getLogger(__name__)
SITE = "https://www.ateliersignore.it/wp-content/uploads"
COVERS = {
    "SFI-2027-01": f"{SITE}/2025/07/eventi-atelier-signore_2.jpg",
    "TRK-2026-01": f"{SITE}/2025/07/banner_collezioni_maison-1536x1055.jpg",
    "OPD": f"{SITE}/2022/09/0001__UCK4388.jpg",
}

# nome, cognome, mail, tel, tipo, fonte, sede, nozze, wa, nl, prov, regione, campagna, collezione, app, data_app, fascia, acq_days_ago
CONTACTS = [
    ("Giulia", "Esposito", "giulia", "+39 333 1234501", "cliente", "meta", "Salerno", "2027-06-12", True, True, "SA", "Campania", "Sposa 2027 – Lancio", "Sposa 2027", True, "2026-03-10", "premium", 400),
    ("Martina", "Russo", "martina", "333 1234502", "lead", "google_form", "Napoli", "2027-09-18", True, False, "NA", "Campania", "", "Sposa 2027", False, None, "media", 20),
    ("Francesca", "Romano", "francesca", "333 1234503", "cliente", "sito", "Roma", "2027-05-22", False, True, "RM", "Lazio", "", "Cerimonia", True, "2026-05-02", "alta", 300),
    ("Chiara", "De Luca", "chiara", "333 1234504", "cliente", "landing_page", "Salerno", "2027-07-03", True, True, "SA", "Campania", "Open Day Primavera", "Sposa 2027", True, "2026-06-15", "alta", 250),
    ("Sara", "Ferrara", "sara", "333 1234505", "lead", "meta", "Napoli", "2027-10-09", True, False, "NA", "Campania", "Sposa 2027 – Lancio", "Sposa 2027", False, None, "media", 45),
    ("Alessia", "Greco", "alessia", "333 1234506", "lead", "manuale", "Roma", "2028-04-15", False, False, "RM", "Lazio", "", "Sposo", False, None, "bassa", 75),
    ("Valentina", "Marino", None, "333 1234507", "lead", "meta", "Salerno", "2027-08-28", True, False, "SA", "Campania", "Open Day Primavera", "Sposa 2027", False, None, "bassa", 5),
    ("Elena", "Conti", "elena", None, "cliente", "sito", "Napoli", "2027-06-26", False, True, "NA", "Campania", "", "Cerimonia", True, "2026-09-01", "premium", 500),
    ("Federica", "Ricci", "federica", "333 1234509", "lead", "google_form", "Salerno", "2027-11-06", True, True, "SA", "Campania", "Sposa 2027 – Lancio", "Sposa 2027", True, "2026-10-20", "alta", 15),
    ("Ilaria", "Gallo", "ilaria", "333 1234510", "cliente", "import", "Roma", None, False, True, "LT", "Lazio", "", "Sposo", True, "2025-12-01", "media", 600),
    ("Beatrice", "Costa", "beatrice", "333 1234511", "lead", "landing_page", "Casagiove", "2028-05-20", True, True, "CE", "Campania", "", "Sposa 2028", False, None, "media", 120),
    ("Noemi", "Fontana", "noemi", "333 1234512", "cliente", "meta", "Salerno", "2027-09-04", True, True, "AV", "Campania", "Open Day Primavera", "Sposa 2027", True, "2026-07-11", "premium", 350),
    ("Giulia", "Esposito", "giulia.esposito.lead", "+39 333 1234501", "lead", "meta", "Salerno", None, False, False, "SA", "Campania", "Sposa 2027 – Lancio", "Sposa 2027", False, None, "bassa", 8),
]


def _rome(y, m, d, h, mi=0) -> str:
    return datetime(y, m, d, h, mi, tzinfo=ROME).astimezone(timezone.utc).isoformat()


def _session(sid, nome, start, end, cap):
    return {"id": sid, "nome": nome, "inizio": start, "fine": end, "capienza": cap}


async def seed_users():
    for email_key, pwd_key, name, role, unlisted in (("ADMIN_EMAIL", "ADMIN_PASSWORD", "Amministrazione Atelier", "admin", True),
                                                     ("OPERATOR_EMAIL", "OPERATOR_PASSWORD", "Operatore Ingresso", "operatore", False),
                                                     ("OPERATOR2_EMAIL", "OPERATOR2_PASSWORD", "Accoglienza Atelier", "operatore", True)):
        email = os.environ[email_key].lower()
        if not await db.users.find_one({"email": email}):
            await db.users.insert_one({"email": email, "password_hash": hash_password(os.environ[pwd_key]), "attivo": True,
                                       "name": name, "role": role, "puo_fuori_lista": unlisted, "created_at": now_iso()})


async def _cover(event_id: str, url: str):
    try:
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        result = await put_object(f"{APP_NAME}/covers/{event_id}/seed.jpg", resp.content, "image/jpeg")
        await db.files.update_one({"storage_path": result["path"]},
                                  {"$set": {"storage_path": result["path"], "content_type": "image/jpeg", "is_deleted": False,
                                            "original_filename": url.rsplit("/", 1)[-1], "created_at": now_iso()}}, upsert=True)
        return result["path"]
    except Exception as e:
        logger.error(f"Seed cover failed: {e}")
        return None


async def seed_demo():
    if await db.meta.find_one({"_id": "seed_v2"}) or await db.events.count_documents({}):
        return
    today = datetime.now(ROME).date()
    ids = {}
    for i, (nome, cognome, mail, tel, tipo, fonte, sede, nozze, wa, nl, prov, reg, camp, coll, app, data_app, fascia, acq) in enumerate(CONTACTS):
        c = Contact(nome=nome, cognome=cognome, email=f"delivered+{mail}@resend.dev" if mail else None, telefono=tel,
                    telefono_norm=normalize_phone(tel), tipo=tipo, fonte=fonte, sede=sede, data_nozze=nozze, consenso_whatsapp=wa,
                    consenso_newsletter=nl, provincia=prov, regione=reg, campagna_meta=camp, collezione_interesse=coll,
                    appuntamento_effettuato=app, data_appuntamento=data_app, fascia_valore=fascia,
                    data_acquisizione=(today - timedelta(days=acq)).isoformat())
        ids[nome if i < 12 else "GiuliaLead"] = str((await db.contacts.insert_one(c.to_mongo())).inserted_id)

    operatore = await db.users.find_one({"role": "operatore"})
    op_name = operatore["name"] if operatore else "Operatore Ingresso"
    ua = "Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari/604.1"
    sent = (datetime.now(timezone.utc) - timedelta(days=3)).isoformat()
    tom = today + timedelta(days=1)

    events = [
        (Event(nome="Sfilata Collezione Sposa 2027", codice="SFI-2027-01", tipologia="sfilata",
               descrizione="Una serata esclusiva per scoprire in anteprima gli abiti della nuova Collezione Sposa 2027, tra pizzi, sete e ricami realizzati a mano.",
               sede="Salerno", indirizzo="Palazzo Genovese, Largo Campo 1, 84121 Salerno",
               data_inizio=_rome(2026, 10, 17, 18, 30), data_fine=_rome(2026, 10, 17, 21, 30), max_partecipanti=60,
               istruzioni="Si prega di presentare il QR personale all'ingresso. Dress code: elegante. Accoglienza dalle 18:00.",
               contatti_organizzativi="Concierge eventi: +39 0823 49 60 44 · info@ateliersignore.it",
               link_mappa="https://maps.google.com/?q=Palazzo+Genovese+Salerno",
               note_riservate="Riservare prima fila alle spose con data nozze entro giugno 2027.", stato="evento_aperto",
               sessioni=[_session("sfi-prima", "Prima uscita", _rome(2026, 10, 17, 18, 30), _rome(2026, 10, 17, 19, 45), 30),
                         _session("sfi-seconda", "Seconda uscita", _rome(2026, 10, 17, 20, 0), _rome(2026, 10, 17, 21, 30), 30)]),
         [("Giulia", "confermato", "CONF2027", 1, "email", "sfi-prima"), ("Sara", "confermato", "SPOSA27", 2, "whatsapp", "sfi-seconda"),
          ("Martina", "inviato", "INVI2027", 0, "whatsapp", None), ("Francesca", "annullato", "ANNU2027", 0, "email", None),
          ("Chiara", "entrato", "ENTR2027", 1, "email", "sfi-prima"), ("Valentina", "da_inviare", "WAPP2027", 0, None, None),
          ("Elena", "da_inviare", "MAIL2027", 0, None, None)]),
        (Event(nome="Trunk Show Collezione Privata", codice="TRK-2026-01", tipologia="trunk_show",
               descrizione="Presentazione riservata della collezione privata in atelier.", sede="Napoli",
               indirizzo="Atelier Signore, Via Calabritto 20, 80121 Napoli",
               data_inizio=_rome(2026, 9, 5, 16), data_fine=_rome(2026, 9, 5, 20), max_partecipanti=20,
               istruzioni="Ingresso su appuntamento.", contatti_organizzativi="+39 081 03 24 451",
               link_mappa="https://maps.google.com/?q=Via+Calabritto+20+Napoli", stato="evento_concluso"),
         [("Giulia", "entrato", "TRNK2026", 0, "email", None), ("Martina", "confermato", "MANC2026", 1, "whatsapp", None),
          ("Chiara", "entrato", "TRKC2026", 0, "email", None)]),
        (Event(nome="Open Day Atelier Casagiove", codice=f"OPD-{tom.year}-01", tipologia="open_day",
               descrizione="Una giornata di prove su appuntamento con le stiliste dell'atelier.", sede="Casagiove",
               indirizzo="Via Appia 395, 81022 Casagiove (CE)",
               data_inizio=_rome(tom.year, tom.month, tom.day, 10), data_fine=_rome(tom.year, tom.month, tom.day, 18), max_partecipanti=8,
               istruzioni="Si consiglia di arrivare 10 minuti prima dell'orario della sessione.",
               contatti_organizzativi="+39 0823 49 60 44 · info@ateliersignore.it",
               link_mappa="https://maps.google.com/?q=Via+Appia+395+Casagiove", stato="evento_aperto",
               sessioni=[_session("opd-mattina", "Mattina", _rome(tom.year, tom.month, tom.day, 10), _rome(tom.year, tom.month, tom.day, 13), 2),
                         _session("opd-pomeriggio", "Pomeriggio", _rome(tom.year, tom.month, tom.day, 15), _rome(tom.year, tom.month, tom.day, 18), 6)]),
         [("Federica", "confermato", "FEDE2026", 1, "email", "opd-mattina"), ("Noemi", "inviato", "NOEM2026", 0, "email", None),
          ("Beatrice", "in_attesa", "BEAT2026", 0, "email", "opd-mattina"), ("Ilaria", "confermato", "ILAR2026", 0, "email", "opd-pomeriggio"),
          ("Elena", "confermato", "ELEN2026", 0, "email", "opd-pomeriggio"), ("Valentina", "confermato", "VALE2026", 0, "whatsapp", "opd-pomeriggio")]),
    ]
    for ev, invites in events:
        event_id = str((await db.events.insert_one(ev.to_mongo())).inserted_id)
        cover = await _cover(event_id, COVERS.get(ev.codice, COVERS["OPD"]))
        if cover:
            await db.events.update_one({"codice": ev.codice}, {"$set": {"cover_path": cover}})
        for n, (nome, stato, code, acc, canale, sid) in enumerate(invites):
            inv = Invitation(event_id=event_id, contact_id=ids[nome], token=new_token(), alt_code=code, stato=stato,
                             accompagnatori=acc, canale=canale, session_id=sid, canale_preferito=canale)
            if canale:
                inv.data_invio, inv.stato_invio = sent, "inviato"
                inv.invii = [{"canale": canale, "tipo": "invito", "at": sent, "esito": "inviato", "motivo": None, "message_id": None}]
            if stato in ("confermato", "entrato"):
                inv.confermato_at = sent
            if stato == "annullato":
                inv.annullato_at = sent
            if stato == "in_attesa":
                inv.attesa_dal = (datetime.now(timezone.utc) - timedelta(hours=5 - n)).isoformat()
            if stato == "entrato":
                inv.entrato_at = ev.data_inizio if ev.stato == "evento_concluso" else now_iso()
                inv.checkin_operatore, inv.checkin_user_agent, inv.checkin_metodo = op_name, ua, "qr"
                if operatore:
                    inv.checkin_operatore_id = str(operatore["_id"])
            await db.invitations.insert_one(inv.to_mongo())
    await db.meta.insert_one({"_id": "seed_v2", "at": now_iso()})
