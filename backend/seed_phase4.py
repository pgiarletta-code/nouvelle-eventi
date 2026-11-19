from core import db, now_iso
from digest import today_rome


async def seed_phase4():
    if await db.meta.find_one({"_id": "seed_v4"}):
        return
    await db.events.update_one({"codice": "SFI-2027-01"}, {"$set": {"iscrizione_pubblica": True}})
    await db.users.update_many({"role": "admin", "digest_email": {"$exists": False}}, {"$set": {"digest_attivo": True}})
    await db.users.update_one({"email": "admin@ateliersignore.it"}, {"$set": {"digest_email": "delivered+admin@resend.dev", "digest_attivo": True}})
    await db.followups.update_one({"stato": "da_contattare", "tipo": "chiamata"}, {"$set": {"data_scadenza": today_rome()}})
    await db.meta.insert_one({"_id": "seed_v4", "at": now_iso()})
