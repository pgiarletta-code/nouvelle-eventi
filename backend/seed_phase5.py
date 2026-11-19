import logging
import os
from datetime import datetime, timedelta

from core import ROME, db, hash_password, new_token, normalize_phone, now_iso, raw_db, set_tenant
from migrate_tenancy import is_preview
from models import Contact, Event, Invitation

logger = logging.getLogger("seed")

DEMO_CONTACTS = [("Marta", "Ferri", "marta.demo", "+39 333 100 2001", True), ("Elisa", "Monti", "elisa.demo", "+39 333 100 2002", True),
                 ("Sara", "Valli", "sara.demo", "+39 333 100 2003", False), ("Giulia", "Bianchi", "giulia", "+39 333 100 2004", True)]


async def seed_phase5():
    """Preview-only demo tenant + multi-tenant user. Never runs on production or if already seeded."""
    if not is_preview() or await raw_db.meta.find_one({"_id": "seed_v5"}) or await raw_db.tenants.find_one({"slug": "atelier-demo"}):
        return
    t = {"nome": "Atelier Demo", "slug": "atelier-demo", "stato": "attivo", "custom_host": None, "created_at": now_iso()}
    t["_id"] = (await raw_db.tenants.insert_one(t)).inserted_id
    tid = str(t["_id"])
    set_tenant(t)
    try:
        await db.settings.update_one({}, {"$set": {"sender_name": "Atelier Demo", "colore_primario": "#1F3A5F", "colore_accento": "#C0835A",
                                                   "logo_static": "/brand/atelier-demo-logo.svg", "atelier_telefono": "+39 02 0000 0000",
                                                   "atelier_email": "info@atelierdemo.it", "atelier_indirizzi": "Via Demo 1, Milano"}}, upsert=True)
        ids = []
        for nome, cognome, mail, tel, wa in DEMO_CONTACTS:
            c = Contact(nome=nome, cognome=cognome, email=f"delivered+{mail}@resend.dev", telefono=tel, telefono_norm=normalize_phone(tel),
                        consenso_whatsapp=wa, consenso_newsletter=True, fonte="manuale", tipo="sposa")
            ids.append((await db.contacts.insert_one(c.to_mongo())).inserted_id)
        start = (datetime.now(ROME) + timedelta(days=20)).replace(hour=18, minute=0, second=0, microsecond=0)
        ev = Event(nome="Presentazione Collezione Demo", codice="DEMO-2026-01", tipologia="sfilata", sede="Showroom Demo",
                   indirizzo="Via Demo 1, Milano", data_inizio=start.isoformat(), data_fine=(start + timedelta(hours=2)).isoformat(),
                   max_partecipanti=40, stato="evento_aperto", iscrizione_pubblica=True)
        eid = (await db.events.insert_one(ev.to_mongo())).inserted_id
        for cid, code, stato in ((ids[0], "DEMO2026", "confermato"), (ids[1], "DEMI2026", "inviato")):
            inv = Invitation(event_id=eid, contact_id=cid, token=new_token(), alt_code=code, stato=stato, canale="email", data_invio=now_iso(),
                             confermato_at=now_iso() if stato == "confermato" else None)
            await db.invitations.insert_one(inv.to_mongo())
    finally:
        set_tenant(None)
    demo_admin = {"email": "admin@atelierdemo.it", "password_hash": hash_password(os.environ["DEMO_ADMIN_PASSWORD"]), "name": "Amministrazione Demo",
                  "attivo": True, "created_at": now_iso()}
    multi = {"email": "multi@studionouvelle.it", "password_hash": hash_password(os.environ["MULTI_USER_PASSWORD"]), "name": "Consulente Multi-cliente",
             "attivo": True, "created_at": now_iso()}
    signore = await raw_db.tenants.find_one({"slug": "atelier-signore"})
    for u, roles in ((demo_admin, [(tid, "admin")]), (multi, [(tid, "admin"), (str(signore["_id"]), "operatore")])):
        existing = await raw_db.users.find_one({"email": u["email"]})
        uid = str(existing["_id"]) if existing else str((await raw_db.users.insert_one(u)).inserted_id)
        for t_id, role in roles:
            await raw_db.memberships.update_one({"user_id": uid, "tenant_id": t_id},
                                                {"$setOnInsert": {"role": role, "puo_fuori_lista": False, "attivo": True,
                                                                  "digest_attivo": False, "created_at": now_iso()}}, upsert=True)
    await raw_db.meta.insert_one({"_id": "seed_v5", "at": now_iso()})
    logger.info("Seed fase 5: cliente atelier-demo creato")
