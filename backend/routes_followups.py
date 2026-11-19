from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import db, now_iso, oid, require_admin
from digest import send_followup_digest, today_rome
from models import FollowUp

router = APIRouter(prefix="/followups", tags=["follow-up"], dependencies=[Depends(require_admin)])
TIPI = {"chiamata": "Chiamata", "appuntamento": "Appuntamento", "preventivo": "Preventivo", "vendita": "Vendita", "altro": "Altro"}
STATI = {"da_contattare": "Da contattare", "fatto": "Fatto"}


async def followups_out(docs: list[dict]) -> list[dict]:
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(d["contact_id"]) for d in docs]}}).to_list(5000)}
    ev_ids = {d["event_id"] for d in docs if d.get("event_id")}
    events = {str(e["_id"]): e for e in await db.events.find({"_id": {"$in": [oid(i) for i in ev_ids]}}, {"nome": 1, "codice": 1}).to_list(500)}
    out = []
    for d in docs:
        f = FollowUp.from_mongo(d).out()
        c = contacts.get(f["contact_id"], {})
        e = events.get(f["event_id"] or "", {})
        out.append({**f, "tipo_label": TIPI.get(f["tipo"], f["tipo"]), "stato_label": STATI.get(f["stato"], f["stato"]),
                    "scaduto": bool(f["stato"] == "da_contattare" and f.get("data_scadenza") and f["data_scadenza"] < today_rome()),
                    "in_scadenza_oggi": bool(f["stato"] == "da_contattare" and f.get("data_scadenza") == today_rome()),
                    "contatto": f"{c.get('nome', '')} {c.get('cognome', '')}".strip(), "evento": e.get("nome"), "evento_codice": e.get("codice")})
    return out


class FollowUpIn(BaseModel):
    contact_id: str
    event_id: Optional[str] = None
    tipo: str = "chiamata"
    data: Optional[str] = None
    data_scadenza: Optional[str] = None
    esito: str = ""
    nota: str = ""
    stato: str = "da_contattare"


class FollowUpPatch(BaseModel):
    tipo: Optional[str] = None
    data: Optional[str] = None
    data_scadenza: Optional[str] = None
    esito: Optional[str] = None
    nota: Optional[str] = None
    stato: Optional[str] = None


def _check(tipo: Optional[str], stato: Optional[str]):
    if tipo is not None and tipo not in TIPI:
        raise HTTPException(status_code=422, detail="Tipo di attività non valido")
    if stato is not None and stato not in STATI:
        raise HTTPException(status_code=422, detail="Stato non valido")


@router.get("")
async def list_followups(event_id: str = "", stato: str = "", tipo: str = "", contact_id: str = ""):
    query = {k: v for k, v in (("event_id", event_id), ("stato", stato), ("tipo", tipo), ("contact_id", contact_id)) if v}
    docs = await db.followups.find(query).sort([("stato", 1), ("data_scadenza", 1), ("data", 1), ("created_at", -1)]).to_list(5000)
    return await followups_out(docs)


@router.post("/digest/invia")
async def send_digest_now():
    return await send_followup_digest()


@router.get("/meta")
async def followups_meta():
    events = await db.events.find({}, {"nome": 1, "codice": 1}).sort("data_inizio", -1).to_list(500)
    return {"tipi": TIPI, "stati": STATI, "eventi": {str(e["_id"]): e["nome"] for e in events}}


@router.post("")
async def create_followup(body: FollowUpIn, user: dict = Depends(require_admin)):
    _check(body.tipo, body.stato)
    if not await db.contacts.find_one({"_id": oid(body.contact_id)}):
        raise HTTPException(status_code=404, detail="Contatto non trovato")
    if body.event_id and not await db.events.find_one({"_id": oid(body.event_id)}):
        raise HTTPException(status_code=404, detail="Evento non trovato")
    f = FollowUp(**body.model_dump(), creato_da=user["name"] or user["email"])
    f.data = f.data or None
    f.data_scadenza = f.data_scadenza or None
    if f.stato == "fatto":
        f.fatto_at = now_iso()
    f.id = str((await db.followups.insert_one(f.to_mongo())).inserted_id)
    return (await followups_out([f.to_mongo()]))[0]


@router.patch("/{followup_id}")
async def update_followup(followup_id: str, body: FollowUpPatch):
    _check(body.tipo, body.stato)
    update = {k: v for k, v in body.model_dump().items() if v is not None}
    for k in ("data", "data_scadenza"):
        if update.get(k) == "":
            update[k] = None
    if body.stato:
        update["fatto_at"] = now_iso() if body.stato == "fatto" else None
    doc = await db.followups.find_one_and_update({"_id": oid(followup_id)}, {"$set": update}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Attività non trovata")
    return (await followups_out([doc]))[0]
