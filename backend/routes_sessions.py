import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from capacity import expire_offers, occupancy, process_waitlist, seats_left
from core import ROME, db, now_iso, oid, require_admin
from models import Event, SessionIn
from reminders import daily_reminder_job, send_reminders_for_event
from settings_service import get_settings
from templates import PLACEHOLDERS, default_testi, TESTI_KEYS, build_email, landing_text, session_label, whatsapp_text

router = APIRouter(tags=["sessioni e inviti avanzati"], dependencies=[Depends(require_admin)])


async def _event(event_id: str) -> Event:
    ev = Event.from_mongo(await db.events.find_one({"_id": oid(event_id)}))
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return ev


def _validate_session(ev: Event, body: SessionIn) -> dict:
    errors = {}
    if not body.nome.strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not body.data:
        errors["data"] = "La data è obbligatoria"
    if not body.ora_inizio:
        errors["ora_inizio"] = "L'ora di inizio è obbligatoria"
    if not body.ora_fine:
        errors["ora_fine"] = "L'ora di fine è obbligatoria"
    if body.capienza is not None and body.capienza < 1:
        errors["capienza"] = "Inserisci un numero maggiore di zero"
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": errors})
    try:
        start = datetime.fromisoformat(f"{body.data}T{body.ora_inizio}").replace(tzinfo=ROME)
        end = datetime.fromisoformat(f"{body.data}T{body.ora_fine}").replace(tzinfo=ROME)
    except ValueError:
        raise HTTPException(status_code=422, detail={"message": "Data o ora non valida", "fields": {"data": "Data o ora non valida"}})
    if end <= start:
        errors["ora_fine"] = "L'ora di fine deve essere successiva all'ora di inizio"
    ev_start = datetime.fromisoformat(ev.data_inizio)
    ev_end = datetime.fromisoformat(ev.data_fine) if ev.data_fine else ev_start.astimezone(ROME).replace(hour=23, minute=59)
    if start < ev_start or end > ev_end:
        errors["data"] = "La sessione deve rientrare nelle date dell'evento"
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": errors})
    return {"nome": body.nome.strip(), "inizio": start.astimezone(timezone.utc).isoformat(),
            "fine": end.astimezone(timezone.utc).isoformat(), "capienza": body.capienza}


async def sessions_out(ev: Event) -> list[dict]:
    total, per = await occupancy(ev.id)
    left = seats_left(ev, total, per)
    out = []
    for s in sorted(ev.sessioni, key=lambda x: x["inizio"]):
        booked = await db.invitations.count_documents({"event_id": ev.id, "session_id": s["id"]})
        out.append({**s, "label": session_label(s), "occupati": per.get(s["id"], 0), "posti_disponibili": left.get(s["id"]), "invitati": booked})
    return out


@router.get("/events/{event_id}/sessions")
async def list_sessions(event_id: str):
    return await sessions_out(await _event(event_id))


@router.post("/events/{event_id}/sessions")
async def add_session(event_id: str, body: SessionIn):
    ev = await _event(event_id)
    s = {"id": uuid.uuid4().hex[:10], **_validate_session(ev, body)}
    await db.events.update_one({"_id": oid(event_id)}, {"$push": {"sessioni": s}})
    return await sessions_out(await _event(event_id))


@router.put("/events/{event_id}/sessions/{session_id}")
async def update_session(event_id: str, session_id: str, body: SessionIn):
    ev = await _event(event_id)
    if not any(s["id"] == session_id for s in ev.sessioni):
        raise HTTPException(status_code=404, detail="Sessione non trovata")
    data = _validate_session(ev, body)
    await db.events.update_one({"_id": oid(event_id), "sessioni.id": session_id},
                               {"$set": {f"sessioni.$.{k}": v for k, v in data.items()}})
    await process_waitlist(event_id)
    return await sessions_out(await _event(event_id))


@router.delete("/events/{event_id}/sessions/{session_id}")
async def delete_session(event_id: str, session_id: str):
    await _event(event_id)
    if await db.invitations.count_documents({"event_id": event_id, "session_id": session_id}):
        raise HTTPException(status_code=409, detail="Impossibile eliminare: ci sono inviti assegnati a questa sessione")
    await db.events.update_one({"_id": oid(event_id)}, {"$pull": {"sessioni": {"id": session_id}}})
    return await sessions_out(await _event(event_id))


# --- Testi invito ---
class TestiIn(BaseModel):
    whatsapp: str = ""
    email_oggetto: str = ""
    email_intestazione: str = ""
    email_corpo: str = ""
    email_condizioni: str = ""
    landing: str = ""
    whatsapp_promemoria: str = ""


@router.get("/events/{event_id}/testi")
async def get_testi(event_id: str):
    ev = await _event(event_id)
    return {"testi": {k: ev.testi.get(k, "") for k in TESTI_KEYS}, "predefiniti": default_testi(), "segnaposto": [f"{{{p}}}" for p in PLACEHOLDERS]}


@router.put("/events/{event_id}/testi")
async def put_testi(event_id: str, body: TestiIn):
    await _event(event_id)
    await db.events.update_one({"_id": oid(event_id)}, {"$set": {"testi": {k: v.strip() for k, v in body.model_dump().items()}}})
    return await get_testi(event_id)


@router.get("/events/{event_id}/anteprima")
async def anteprima(event_id: str, invitation_id: Optional[str] = None):
    ev = await _event(event_id)
    query = {"event_id": event_id, **({"_id": oid(invitation_id)} if invitation_id else {})}
    inv = await db.invitations.find_one(query, sort=[("session_id", -1), ("created_at", 1)])
    if inv:
        contact = await db.contacts.find_one({"_id": oid(inv["contact_id"])}) or {}
    else:
        first = sorted(ev.sessioni, key=lambda x: x["inizio"])[:1]
        inv = {"token": "anteprima", "alt_code": "ABC1234", "session_id": first[0]["id"] if first else None}
        contact = {"nome": "Giulia", "cognome": "Esposito"}
    event = ev.to_mongo()
    subject, html = build_email("invito", contact, event, inv, await get_settings(), preview=True)
    return {"ospite": f"{contact.get('nome', '')} {contact.get('cognome', '')}".strip(), "email_oggetto": subject, "email_html": html,
            "whatsapp": whatsapp_text(contact, event, inv), "landing": landing_text(contact, event, inv),
            "sessione": session_label(next((s for s in ev.sessioni if s["id"] == inv.get("session_id")), None))}


# --- Promemoria ---
class PromemoriaIn(BaseModel):
    attivo: bool


@router.patch("/events/{event_id}/promemoria")
async def toggle_promemoria(event_id: str, body: PromemoriaIn):
    await _event(event_id)
    await db.events.update_one({"_id": oid(event_id)}, {"$set": {"promemoria_attivo": body.attivo}})
    return {"promemoria_attivo": body.attivo}


@router.post("/events/{event_id}/promemoria/invia")
async def send_promemoria_now(event_id: str):
    await _event(event_id)
    res = await send_reminders_for_event(event_id)
    return {**res, "message": f"Promemoria inviati: {res['inviati']} · già inviati: {res['gia_inviati']} · senza email: {res['senza_email']}"
                              + (f" · errori: {res['errori']}" if res["errori"] else "")}


@router.post("/admin/jobs/promemoria")
async def run_reminder_job():
    """Test hook: runs the daily 09:00 job now (events starting tomorrow, Europe/Rome)."""
    return {"risultati": await daily_reminder_job()}


# --- Lista d'attesa ---
@router.get("/events/{event_id}/waitlist")
async def waitlist(event_id: str):
    ev = await _event(event_id)
    docs = await db.invitations.find({"event_id": event_id, "stato": "in_attesa"}).sort("attesa_dal", 1).to_list(5000)
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(d["contact_id"]) for d in docs]}}).to_list(5000)}
    sessions = {s["id"]: s for s in ev.sessioni}
    now = now_iso()
    return [{"id": str(d["_id"]), "posizione": i + 1, "nome": contacts.get(d["contact_id"], {}).get("nome", ""),
             "cognome": contacts.get(d["contact_id"], {}).get("cognome", ""), "alt_code": d["alt_code"],
             "accompagnatori": d.get("accompagnatori", 0), "sessione": session_label(sessions.get(d.get("session_id"))) or None,
             "attesa_dal": d.get("attesa_dal"), "offerta_scadenza": d.get("offerta_scadenza"),
             "offerta_attiva": bool(d.get("offerta_scadenza") and d["offerta_scadenza"] > now),
             "offerta_email_errore": d.get("offerta_email_errore")} for i, d in enumerate(docs)]


@router.post("/invitations/{invitation_id}/simula-scadenza-offerta")
async def simulate_offer_expiry(invitation_id: str):
    """Test hook: forces the 24h waiting-list offer to expire now and runs the expiry job."""
    inv = await db.invitations.find_one({"_id": oid(invitation_id)})
    if not inv or inv.get("stato") != "in_attesa" or not inv.get("offerta_scadenza"):
        raise HTTPException(status_code=409, detail="Nessuna offerta attiva per questo invito")
    past = (datetime.fromisoformat(now_iso()) - timedelta(seconds=1)).isoformat()
    await db.invitations.update_one({"_id": inv["_id"]}, {"$set": {"offerta_scadenza": past}})
    expired = await expire_offers(inv["event_id"])
    return {"scadute": expired, "lista": await waitlist(inv["event_id"])}


@router.post("/admin/jobs/scadenza-offerte")
async def run_expiry_job():
    return {"scadute": await expire_offers()}

