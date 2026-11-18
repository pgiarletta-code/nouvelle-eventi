from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from capacity import queue_position
from channels import CHANNELS
from core import db, now_iso, oid, require_admin
from models import Invitation
from templates import session_label, session_of
from tracking import TRACK_LABELS, tracking_summary

router = APIRouter(prefix="/invitations", tags=["inviti"], dependencies=[Depends(require_admin)])
SENDABLE = ("da_inviare", "inviato", "errore")


class SendIn(BaseModel):
    invitation_ids: list[str]


async def _record_send(inv: Invitation, canale: str, error: str | None, msg_id: str | None = None) -> dict:
    now = now_iso()
    update = {"canale": canale, "stato_invio": "errore" if error else "inviato", "errore_motivo": error}
    if not error:
        update["data_invio"] = now
    if inv.stato in SENDABLE:
        update["stato"] = "errore" if error else "inviato"
    entry = {"canale": canale, "tipo": "invito", "at": now, "esito": "errore" if error else "inviato", "motivo": error, "message_id": msg_id}
    doc = await db.invitations.find_one_and_update({"_id": oid(inv.id)}, {"$set": update, "$push": {"invii": entry}}, return_document=True)
    return Invitation.from_mongo(doc).out()


@router.post("/send-email")
async def send_email_invitations(body: SendIn):
    results = []
    for inv_id in dict.fromkeys(body.invitation_ids):
        doc = await db.invitations.find_one({"_id": oid(inv_id)})
        if not doc:
            continue
        inv = Invitation.from_mongo(doc)
        contact = await db.contacts.find_one({"_id": oid(inv.contact_id)}) or {}
        event = await db.events.find_one({"_id": oid(inv.event_id)}) or {}
        error, msg_id = await CHANNELS["email"].send(contact, event, inv.out())
        results.append({"id": inv.id, "ok": error is None, "errore": error, "invitation": await _record_send(inv, "email", error, msg_id)})
    sent = sum(1 for r in results if r["ok"])
    failed = len(results) - sent
    msg = f"{sent} email inviate" + (f", {failed} in errore" if failed else "")
    return {"inviati": sent, "errori": failed, "message": msg, "results": results}


@router.post("/{invitation_id}/whatsapp")
async def whatsapp_invitation(invitation_id: str):
    doc = await db.invitations.find_one({"_id": oid(invitation_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    inv = Invitation.from_mongo(doc)
    contact = await db.contacts.find_one({"_id": oid(inv.contact_id)}) or {}
    event = await db.events.find_one({"_id": oid(inv.event_id)}) or {}
    url = CHANNELS["whatsapp"].link(contact, event, inv.out())
    if not url:
        raise HTTPException(status_code=422, detail="Telefono mancante")
    return {"whatsapp_url": url, "invitation": await _record_send(inv, "whatsapp", None)}


class NoteIn(BaseModel):
    note_operatore: str = ""


class InvitationPatch(BaseModel):
    session_id: Optional[str] = None
    canale_preferito: Optional[str] = None


@router.patch("/{invitation_id}")
async def patch_invitation(invitation_id: str, body: InvitationPatch):
    doc = await db.invitations.find_one({"_id": oid(invitation_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    event = await db.events.find_one({"_id": oid(doc["event_id"])}) or {}
    update = {}
    if "canale_preferito" in body.model_fields_set:
        update["canale_preferito"] = body.canale_preferito if body.canale_preferito in ("email", "whatsapp") else None
    if "session_id" in body.model_fields_set:
        if body.session_id and body.session_id not in {s["id"] for s in event.get("sessioni") or []}:
            raise HTTPException(status_code=422, detail="Sessione non valida")
        if doc["stato"] in ("confermato", "entrato", "in_attesa") and body.session_id != doc.get("session_id"):
            raise HTTPException(status_code=409, detail="L'invitato ha già una prenotazione: la sessione si modifica dalla pagina personale")
        update["session_id"] = body.session_id or None
    doc = await db.invitations.find_one_and_update({"_id": doc["_id"]}, {"$set": update}, return_document=True)
    return Invitation.from_mongo(doc).out()


@router.get("/{invitation_id}")
async def invitation_detail(invitation_id: str):
    doc = await db.invitations.find_one({"_id": oid(invitation_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    inv = Invitation.from_mongo(doc)
    event = await db.events.find_one({"_id": oid(inv.event_id)}) or {}
    return {**inv.out(), "sessione": session_label(session_of(event, inv.out())) or None, "tracking_summary": tracking_summary(inv.out()),
            "tracking_labels": TRACK_LABELS, "posizione_attesa": await queue_position(doc)}


@router.patch("/{invitation_id}/assistenza/{index}")
async def resolve_assistenza(invitation_id: str, index: int):
    res = await db.invitations.update_one({"_id": oid(invitation_id), f"richieste_assistenza.{index}": {"$exists": True}},
                                          {"$set": {f"richieste_assistenza.{index}.gestita": True, f"richieste_assistenza.{index}.gestita_at": now_iso()}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Richiesta non trovata")
    return await invitation_detail(invitation_id)


@router.patch("/{invitation_id}/note")
async def update_note(invitation_id: str, body: NoteIn):
    doc = await db.invitations.find_one_and_update({"_id": oid(invitation_id)},
                                                   {"$set": {"note_operatore": body.note_operatore.strip()}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return Invitation.from_mongo(doc).out()


class BloccoIn(BaseModel):
    motivo: str = ""


@router.post("/{invitation_id}/blocca")
async def block_invitation(invitation_id: str, body: BloccoIn):
    doc = await db.invitations.find_one_and_update({"_id": oid(invitation_id)}, {"$set": {
        "bloccato": True, "bloccato_at": now_iso(), "bloccato_motivo": body.motivo.strip()[:500]}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return await invitation_detail(invitation_id)


@router.post("/{invitation_id}/sblocca")
async def unblock_invitation(invitation_id: str):
    doc = await db.invitations.find_one_and_update({"_id": oid(invitation_id)}, {"$set": {
        "bloccato": False, "bloccato_at": None, "bloccato_motivo": ""}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return await invitation_detail(invitation_id)
