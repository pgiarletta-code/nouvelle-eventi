from core import db, now_iso, oid
from settings_service import tracking_capabilities

TRACK_LABELS = {"consegna": "Consegna", "apertura": "Apertura", "click": "Click", "bounce": "Bounce", "reclamo": "Segnalazione spam", "disiscrizione": "Disiscrizione"}


def tracking_summary(inv: dict) -> dict:
    caps = tracking_capabilities()
    out = {}
    for tipo in TRACK_LABELS:
        events = [t for t in inv.get("tracking") or [] if t.get("tipo") == tipo]
        out[tipo] = {"disponibile": caps[tipo] or bool(events), "prima": events[0]["at"] if events else None,
                     "ultima": events[-1]["at"] if events else None, "conteggio": len(events)}
    return out


async def record_tracking(query: dict, tipo: str, fonte: str, email: str = "") -> dict | None:
    if tipo == "apertura":
        query = {**query, "invii": {"$elemMatch": {"canale": "email", "esito": "inviato"}}}
    entry = {"tipo": tipo, "at": now_iso(), "fonte": fonte, "email": email}
    inv = await db.invitations.find_one_and_update(query, {"$push": {"tracking": {"$each": [entry], "$slice": -300}}})
    if inv and tipo == "disiscrizione":
        res = await db.contacts.update_one({"_id": oid(inv["contact_id"]), "consenso_newsletter": True},
                                           {"$set": {"consenso_newsletter": False, "updated_at": now_iso()}})
        if res.modified_count:
            await db.contacts.update_one({"_id": oid(inv["contact_id"])}, {
                "$push": {"modifiche": {"at": now_iso(), "campo": "consenso_newsletter", "da": "sì", "a": "no", "fonte": "Disiscrizione email"}}})
    return inv
