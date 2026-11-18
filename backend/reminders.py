import logging
from datetime import datetime, timedelta

from core import ROME, db, now_iso, oid
from channels import CHANNELS

logger = logging.getLogger(__name__)


async def send_reminders_for_event(event_id: str) -> dict:
    """Idempotent: each invitation is claimed atomically and gets at most one reminder."""
    event = await db.events.find_one({"_id": oid(event_id)})
    out = {"inviati": 0, "gia_inviati": 0, "senza_email": 0, "errori": 0}
    if not event or event.get("stato") in ("evento_annullato", "evento_archiviato"):
        return out
    invs = await db.invitations.find({"event_id": event_id, "stato": "confermato"}).to_list(5000)
    for inv in invs:
        if inv.get("promemoria_inviato_at"):
            out["gia_inviati"] += 1
            continue
        contact = await db.contacts.find_one({"_id": oid(inv["contact_id"])}) or {}
        if not contact.get("email"):
            out["senza_email"] += 1
            continue
        claimed = await db.invitations.find_one_and_update(
            {"_id": inv["_id"], "promemoria_inviato_at": None, "promemoria_in_invio": {"$ne": True}},
            {"$set": {"promemoria_in_invio": True}})
        if not claimed:
            out["gia_inviati"] += 1
            continue
        error, msg_id = await CHANNELS["email"].send(contact, event, inv, "promemoria")
        entry = {"canale": "email", "tipo": "promemoria", "at": now_iso(), "esito": "errore" if error else "inviato", "motivo": error, "message_id": msg_id}
        update = {"$unset": {"promemoria_in_invio": ""}, "$push": {"invii": entry}}
        if not error:
            update["$set"] = {"promemoria_inviato_at": now_iso()}
            out["inviati"] += 1
        else:
            out["errori"] += 1
        await db.invitations.update_one({"_id": inv["_id"]}, update)
    return out


async def daily_reminder_job() -> list[dict]:
    """Runs at 09:00 Europe/Rome: events starting tomorrow with reminder enabled."""
    tomorrow = (datetime.now(ROME) + timedelta(days=1)).date()
    results = []
    for ev in await db.events.find({"stato": {"$nin": ["evento_annullato", "evento_archiviato", "evento_concluso"]}}).to_list(1000):
        if datetime.fromisoformat(ev["data_inizio"]).astimezone(ROME).date() != tomorrow:
            continue
        if not ev.get("promemoria_attivo", True):
            results.append({"evento": ev["nome"], "event_id": str(ev["_id"]), "saltato": True, "motivo": "Promemoria disattivato"})
            continue
        res = await send_reminders_for_event(str(ev["_id"]))
        results.append({"evento": ev["nome"], "event_id": str(ev["_id"]), "saltato": False, **res})
    logger.info(f"Promemoria giornaliero: {results}")
    return results
