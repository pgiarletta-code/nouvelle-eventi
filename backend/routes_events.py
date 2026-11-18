import re
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from channels import CHANNELS
from core import EVENT_STATI, ROME, TIPOLOGIE, db, invite_link, now_iso, oid, parse_rome, require_admin
from models import Event, EventIn, Invitation
from storage import APP_NAME, put_object
from templates import session_label, session_of
from tracking import tracking_summary

router = APIRouter(prefix="/events", tags=["eventi"], dependencies=[Depends(require_admin)])


async def event_counters(event_id: str) -> dict:
    invs = await db.invitations.find({"event_id": event_id}, {"stato": 1, "data_invio": 1, "confermato_at": 1, "accompagnatori": 1, "fuori_lista": 1}).to_list(10000)
    confirmed = [i for i in invs if i.get("confermato_at") and i["stato"] in ("confermato", "entrato")]
    return {
        "invitati": sum(1 for i in invs if not i.get("fuori_lista")),
        "fuori_lista": sum(1 for i in invs if i.get("fuori_lista")),
        "inviati": sum(1 for i in invs if i.get("data_invio")),
        "confermati": len(confirmed),
        "annullati": sum(1 for i in invs if i["stato"] == "annullato"),
        "entrati": sum(1 for i in invs if i["stato"] == "entrato"),
        "in_attesa": sum(1 for i in invs if i["stato"] == "in_attesa"),
        "posti_confermati": sum(1 + (i.get("accompagnatori") or 0) for i in confirmed),
    }


def event_out(ev: Event, counters: Optional[dict] = None) -> dict:
    data = ev.out()
    data["stato_label"] = EVENT_STATI.get(ev.stato, ev.stato)
    data["tipologia_label"] = TIPOLOGIE.get(ev.tipologia, ("Altro",))[0]
    data["cover_url"] = f"/api/files/{ev.cover_path}" if ev.cover_path else None
    if counters is not None:
        data["counters"] = counters
    return data


async def _next_code(tipologia: str, data_inizio: Optional[str]) -> str:
    prefix = TIPOLOGIE.get(tipologia, ("", "EVT"))[1]
    year = datetime.fromisoformat(data_inizio).astimezone(ROME).year if data_inizio else datetime.now(ROME).year
    base = f"{prefix}-{year}-"
    n = await db.events.count_documents({"codice": {"$regex": f"^{re.escape(base)}"}}) + 1
    while await db.events.find_one({"codice": f"{base}{n:02d}"}):
        n += 1
    return f"{base}{n:02d}"


async def _validate(body: EventIn, event_id: Optional[str] = None) -> dict:
    errors = {}
    if not (body.nome or "").strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not (body.sede or "").strip():
        errors["sede"] = "La sede è obbligatoria"
    start = end = None
    try:
        start = parse_rome(body.data_inizio)
        end = parse_rome(body.data_fine)
    except ValueError:
        errors["data_inizio"] = "Data non valida"
    if not start and "data_inizio" not in errors:
        errors["data_inizio"] = "La data di inizio è obbligatoria"
    if start and end and end < start:
        errors["data_fine"] = "La data di fine non può essere precedente alla data di inizio"
    if body.tipologia not in TIPOLOGIE:
        errors["tipologia"] = "Tipologia non valida"
    if body.stato not in EVENT_STATI:
        errors["stato"] = "Stato non valido"
    if body.max_partecipanti is not None and body.max_partecipanti < 1:
        errors["max_partecipanti"] = "Inserisci un numero maggiore di zero"
    codice = (body.codice or "").strip().upper()
    if codice:
        dup = await db.events.find_one({"codice": codice})
        if dup and str(dup["_id"]) != event_id:
            errors["codice"] = "Codice già in uso"
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": errors})
    data = body.model_dump()
    data.update(nome=body.nome.strip(), sede=body.sede.strip(), data_inizio=start, data_fine=end,
                codice=codice or await _next_code(body.tipologia, start))
    return data


@router.get("")
async def list_events(stato: str = "", q: str = ""):
    query: dict = {}
    if stato:
        query["stato"] = stato
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        query["$or"] = [{"nome": rx}, {"codice": rx}, {"sede": rx}]
    docs = await db.events.find(query).sort("data_inizio", -1).to_list(500)
    return [event_out(Event.from_mongo(d), await event_counters(str(d["_id"]))) for d in docs]


@router.get("/next-code")
async def next_code(tipologia: str = "sfilata", data_inizio: str = ""):
    try:
        start = parse_rome(data_inizio) if data_inizio else None
    except ValueError:
        start = None
    return {"codice": await _next_code(tipologia, start)}


@router.post("")
async def create_event(body: EventIn):
    ev = Event(**await _validate(body))
    try:
        res = await db.events.insert_one(ev.to_mongo())
    except DuplicateKeyError:
        raise HTTPException(status_code=422, detail={"message": "Codice già in uso", "fields": {"codice": "Codice già in uso"}})
    ev.id = str(res.inserted_id)
    return event_out(ev, await event_counters(ev.id))


async def _get_event(event_id: str) -> Event:
    doc = await db.events.find_one({"_id": oid(event_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return Event.from_mongo(doc)


@router.get("/{event_id}")
async def get_event(event_id: str):
    ev = await _get_event(event_id)
    return event_out(ev, await event_counters(ev.id))


@router.put("/{event_id}")
async def update_event(event_id: str, body: EventIn):
    await _get_event(event_id)
    data = await _validate(body, event_id)
    doc = await db.events.find_one_and_update({"_id": oid(event_id)}, {"$set": data}, return_document=True)
    return event_out(Event.from_mongo(doc), await event_counters(event_id))


class StatoIn(BaseModel):
    stato: str


@router.patch("/{event_id}/stato")
async def set_stato(event_id: str, body: StatoIn):
    if body.stato not in EVENT_STATI:
        raise HTTPException(status_code=422, detail="Stato non valido")
    doc = await db.events.find_one_and_update({"_id": oid(event_id)}, {"$set": {"stato": body.stato}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return event_out(Event.from_mongo(doc), await event_counters(event_id))


ALLOWED_IMG = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}


@router.post("/{event_id}/cover")
async def upload_cover(event_id: str, file: UploadFile = File(...)):
    await _get_event(event_id)
    ext = ALLOWED_IMG.get(file.content_type or "")
    if not ext:
        raise HTTPException(status_code=422, detail="Formato immagine non supportato (JPG, PNG, WEBP)")
    data = await file.read()
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="Immagine troppo grande (max 8 MB)")
    path = f"{APP_NAME}/covers/{event_id}/{uuid.uuid4()}.{ext}"
    try:
        result = await put_object(path, data, file.content_type)
    except Exception:
        raise HTTPException(status_code=502, detail="Caricamento immagine non riuscito")
    await db.files.insert_one({"storage_path": result["path"], "original_filename": file.filename,
                               "content_type": file.content_type, "size": result.get("size"), "is_deleted": False,
                               "created_at": now_iso()})
    doc = await db.events.find_one_and_update({"_id": oid(event_id)}, {"$set": {"cover_path": result["path"]}}, return_document=True)
    return event_out(Event.from_mongo(doc), await event_counters(event_id))


@router.get("/{event_id}/invitations")
async def list_invitations(event_id: str, stato: str = "", q: str = ""):
    ev = await _get_event(event_id)
    query: dict = {"event_id": event_id}
    if stato:
        query["stato"] = stato
    invs = [Invitation.from_mongo(d) for d in await db.invitations.find(query).sort("created_at", 1).to_list(5000)]
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(i.contact_id) for i in invs]}}).to_list(5000)}
    ev_doc = ev.to_mongo()
    out = []
    needle = q.strip().lower()
    for inv in invs:
        c = contacts.get(inv.contact_id)
        if not c:
            continue
        full = f"{c.get('nome', '')} {c.get('cognome', '')}".strip()
        if needle and needle not in f"{full} {c.get('email') or ''} {inv.alt_code}".lower():
            continue
        out.append({**inv.out(), "contatto": {"id": inv.contact_id, "nome": c.get("nome", ""), "cognome": c.get("cognome", ""),
                                              "email": c.get("email"), "telefono": c.get("telefono")},
                    "link": invite_link(inv.token), "whatsapp_url": CHANNELS["whatsapp"].link(c, ev_doc, inv.out()),
                    "sessione": session_label(session_of(ev_doc, inv.out())) or None,
                    "assistenza_aperte": sum(1 for r in inv.richieste_assistenza if not r.get("gestita")),
                    "tracking_summary": tracking_summary(inv.out())})
    return out
