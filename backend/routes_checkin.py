import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from core import EVENT_STATI, db, now_iso, oid, require_staff
from models import CheckinLog, Invitation
from templates import session_label, session_of

router = APIRouter(prefix="/checkin", tags=["check-in"], dependencies=[Depends(require_staff)])
WINDOW = timedelta(minutes=30)
MESSAGES = {"valido": "Accesso autorizzato", "gia_utilizzato": "Invito già utilizzato", "non_valido": "Invito non valido",
            "evento_diverso": "Evento diverso", "annullato": "Invito annullato", "sessione_errata": "Sessione errata"}


async def _stats(event_id: str) -> dict:
    entrati = await db.invitations.count_documents({"event_id": event_id, "stato": "entrato"})
    confermati = await db.invitations.count_documents({"event_id": event_id, "$or": [
        {"stato": "confermato"}, {"stato": "entrato"}]})
    return {"entrati": entrati, "confermati": confermati}


@router.get("/events")
async def checkin_events():
    docs = await db.events.find({"stato": {"$ne": "evento_archiviato"}}).sort("data_inizio", -1).to_list(200)
    return [{"id": str(d["_id"]), "nome": d["nome"], "codice": d["codice"], "sede": d.get("sede", ""),
             "data_inizio": d.get("data_inizio"), "stato": d["stato"], "stato_label": EVENT_STATI.get(d["stato"])} for d in docs]


@router.get("/events/{event_id}/stats")
async def checkin_stats(event_id: str):
    return await _stats(event_id)


@router.get("/events/{event_id}/search")
async def search(event_id: str, q: str = ""):
    if len(q.strip()) < 2:
        return []
    rx = {"$regex": re.escape(q.strip()), "$options": "i"}
    parts = q.strip().split()
    ors = [{"nome": rx}, {"cognome": rx}]
    if len(parts) > 1:
        ors.append({"nome": {"$regex": re.escape(parts[0]), "$options": "i"},
                    "cognome": {"$regex": re.escape(" ".join(parts[1:])), "$options": "i"}})
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"$or": ors}).to_list(200)}
    ev = await db.events.find_one({"_id": oid(event_id)}) or {}
    invs = await db.invitations.find({"event_id": event_id, "contact_id": {"$in": list(contacts)}}).to_list(200)
    return [{"id": str(i["_id"]), "nome": contacts[i["contact_id"]].get("nome", ""), "cognome": contacts[i["contact_id"]].get("cognome", ""),
             "stato": i["stato"], "accompagnatori": i.get("accompagnatori", 0), "entrato_at": i.get("entrato_at"),
             "alt_code": i["alt_code"], "sessione": session_label(session_of(ev, i)) or None} for i in invs]


class CheckinIn(BaseModel):
    event_id: str
    valore: Optional[str] = None
    invitation_id: Optional[str] = None
    metodo: str = "codice"
    forza: bool = False


def _session_check(ev: dict, inv: Invitation) -> tuple[Optional[str], bool, Optional[dict]]:
    """Returns (blocking_esito, fuori_fascia, booked_session)."""
    booked = session_of(ev, inv.out())
    if not booked:
        return None, False, None
    now = datetime.now(timezone.utc)
    start, end = datetime.fromisoformat(booked["inizio"]), datetime.fromisoformat(booked["fine"])
    if start - WINDOW <= now <= end + WINDOW:
        return None, False, booked
    in_other = any(datetime.fromisoformat(s["inizio"]) <= now <= datetime.fromisoformat(s["fine"])
                   for s in ev.get("sessioni") or [] if s["id"] != booked["id"])
    return ("sessione_errata" if in_other else None), True, booked


def _extract(valore: str) -> str:
    v = valore.strip()
    m = re.search(r"/invito/([A-Za-z0-9_\-]+)", v)
    return m.group(1) if m else v


async def _find(body: CheckinIn) -> Optional[Invitation]:
    if body.invitation_id:
        if not re.fullmatch(r"[0-9a-f]{24}", body.invitation_id):
            return None
        return Invitation.from_mongo(await db.invitations.find_one({"_id": oid(body.invitation_id)}))
    v = _extract(body.valore or "")
    if not v:
        return None
    doc = await db.invitations.find_one({"token": v}) or await db.invitations.find_one({"alt_code": v.upper().replace(" ", "")})
    return Invitation.from_mongo(doc)


@router.post("")
async def checkin(body: CheckinIn, request: Request, user: dict = Depends(require_staff)):
    ev = await db.events.find_one({"_id": oid(body.event_id)})
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    ua = request.headers.get("user-agent", "")[:300]
    inv = await _find(body)
    result: dict = {}
    if not inv:
        esito = "non_valido"
    elif inv.event_id != body.event_id:
        esito = "evento_diverso"
        other = await db.events.find_one({"_id": oid(inv.event_id)}, {"nome": 1})
        result["altro_evento"] = other["nome"] if other else None
    elif inv.stato == "annullato":
        esito = "annullato"
    elif inv.stato == "entrato":
        esito = "gia_utilizzato"
        await db.invitations.update_one({"_id": oid(inv.id)}, {"$inc": {"tentativi_ripetuti": 1}})
    else:
        blocking, fuori_fascia, booked = _session_check(ev, inv)
        if booked:
            result["sessione_prenotata"] = session_label(booked)
        if blocking and not body.forza:
            esito = blocking
            result["invitation_id"] = inv.id
        else:
            manual = bool(blocking and body.forza)
            now = now_iso()
            updated = await db.invitations.find_one_and_update(
                {"_id": oid(inv.id), "stato": {"$nin": ["annullato", "entrato"]}},
                {"$set": {"stato": "entrato", "entrato_at": now, "checkin_operatore": user["name"] or user["email"],
                          "checkin_operatore_id": user["id"], "checkin_user_agent": ua, "checkin_metodo": body.metodo,
                          "checkin_fuori_fascia": fuori_fascia, "checkin_autorizzato_manualmente": manual}},
                return_document=True)
            if updated:
                esito, inv = "valido", Invitation.from_mongo(updated)
                result.update(fuori_fascia=fuori_fascia, autorizzato_manualmente=manual)
            else:
                fresh = Invitation.from_mongo(await db.invitations.find_one({"_id": oid(inv.id)}))
                esito = "gia_utilizzato" if fresh.stato == "entrato" else "annullato"
                inv = fresh
            if esito == "gia_utilizzato":
                await db.invitations.update_one({"_id": oid(inv.id)}, {"$inc": {"tentativi_ripetuti": 1}})
    if inv and esito in ("valido", "gia_utilizzato", "annullato", "sessione_errata"):
        contact = await db.contacts.find_one({"_id": oid(inv.contact_id)}) or {}
        result.update(ospite=f"{contact.get('nome', '')} {contact.get('cognome', '')}".strip(),
                      accompagnatori=inv.accompagnatori, entrato_at=inv.entrato_at,
                      operatore_ingresso=inv.checkin_operatore, stato_precedente=inv.stato)
    log = CheckinLog(event_id=body.event_id, invitation_id=inv.id if inv else None, contact_id=inv.contact_id if inv else None,
                     esito=esito, valore=(body.valore or body.invitation_id or "")[:200], metodo=body.metodo,
                     operatore=user["name"] or user["email"], operatore_id=user["id"], user_agent=ua,
                     fuori_fascia=bool(result.get("fuori_fascia")), autorizzato_manualmente=bool(result.get("autorizzato_manualmente")))
    await db.checkin_logs.insert_one(log.to_mongo())
    return {"esito": esito, "messaggio": MESSAGES[esito], **result, "stats": await _stats(body.event_id)}
