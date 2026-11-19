"""Invitation delivery channels. Phase 4 will add an API-based WhatsApp channel (nouvellewhatsapp)."""
from typing import Optional
from urllib.parse import quote

from core import db, now_iso, oid
from emailer import EmailError, send_email
from settings_service import get_settings
from templates import build_email, whatsapp_text


class EmailChannel:
    name = "email"

    async def send(self, contact: dict, event: dict, inv: dict, kind: str = "invito", extra: Optional[dict] = None) -> tuple[Optional[str], Optional[str]]:
        """Returns (error_reason, message_id)."""
        if not contact.get("email"):
            return "Email mancante", None
        settings = await get_settings()
        subject, html = build_email(kind, contact, event, inv, settings, extra)
        try:
            return None, await send_email(to=contact["email"], subject=subject, html=html, from_name=settings["sender_name"], reply_to=settings.get("reply_to"))
        except EmailError as e:
            return str(e), None
        except ValueError as e:
            return f"Contenuto email non valido: {e}", None


class WhatsAppLinkChannel:
    name = "whatsapp"

    def link(self, contact: dict, event: dict, inv: dict, key: str = "whatsapp") -> Optional[str]:
        phone = contact.get("telefono_norm")
        if not phone:
            return None
        return f"https://wa.me/{phone}?text={quote(whatsapp_text(contact, event, inv, key))}"


CHANNELS = {"email": EmailChannel(), "whatsapp": WhatsAppLinkChannel()}


async def send_kind_email(inv_id, kind: str, extra: Optional[dict] = None) -> Optional[str]:
    """Send a non-invite email (promemoria / posto_liberato) and log it in invii. Returns error or None."""
    inv = await db.invitations.find_one({"_id": oid(str(inv_id))})
    if not inv:
        return "Invito non trovato"
    contact = await db.contacts.find_one({"_id": oid(inv["contact_id"])}) or {}
    event = await db.events.find_one({"_id": oid(inv["event_id"])}) or {}
    error, msg_id = await CHANNELS["email"].send(contact, event, inv, kind, extra)
    entry = {"canale": "email", "tipo": kind, "at": now_iso(), "esito": "errore" if error else "inviato", "motivo": error, "message_id": msg_id}
    await db.invitations.update_one({"_id": inv["_id"]}, {"$push": {"invii": entry}})
    return error
