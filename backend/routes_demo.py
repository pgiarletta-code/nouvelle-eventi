import os
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

from html import escape

from core import client_ip, now_iso, oid, raw_db, require_superadmin
from emailer import send_email

router = APIRouter(tags=["richieste demo"])
EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
SETTORI = ("Atelier sposa", "Moda e showroom", "Eventi e hospitality", "Altro")
STATI = ("nuova", "contattata", "chiusa")
WINDOW, MAX_REQ = timedelta(minutes=10), 5


class DemoIn(BaseModel):
    nome: str = ""
    cognome: str = ""
    azienda: str = ""
    email: str = ""
    telefono: str = ""
    settore: str = ""
    messaggio: str = ""
    consenso_privacy: bool = False


DEFAULT_NOTIFY = "pgiarletta@studionouvelle.it"


class PlatformSettingsIn(BaseModel):
    demo_notify_email: str = ""


async def notify_email() -> str:
    doc = await raw_db.platform_settings.find_one({"_id": "platform"}) or {}
    return doc.get("demo_notify_email") or os.environ.get("DEMO_NOTIFY_EMAIL") or DEFAULT_NOTIFY


class DemoPatch(BaseModel):
    stato: Optional[str] = None
    note: Optional[str] = None


def _ip(request: Request) -> str:
    return client_ip(request)


def _out(d: dict) -> dict:
    return {"id": str(d["_id"]), **{k: d.get(k, "") for k in ("nome", "cognome", "azienda", "email", "telefono", "settore", "messaggio", "stato", "note", "created_at", "updated_at")}}


async def _notify(doc: dict, raise_errors: bool = False) -> str:
    rows = "".join(f"<tr><td style='padding:4px 12px 4px 0;color:#6B7280'>{k}</td><td style='padding:4px 0'>{escape(doc.get(f) or '–')}</td></tr>"
                   for k, f in (("Nome", "nome"), ("Cognome", "cognome"), ("Azienda", "azienda"), ("Email", "email"), ("Telefono", "telefono"),
                                ("Settore", "settore"), ("Messaggio", "messaggio")))
    html = (f"<div style=\"font-family:Jost,Futura,Century Gothic,Arial,sans-serif;color:#1B2A5E\"><h2 style=\"font-weight:600\">Nuova richiesta demo</h2>"
            f"<table style=\"font-size:14px\">{rows}</table><p style=\"font-size:12px;color:#6B7280\">Gestiscila da Piattaforma → Richieste demo.</p></div>")
    to = await notify_email()
    try:
        msg_id = await send_email(to=to, subject=f"Nuova richiesta demo – {doc['azienda'][:80]}", html=html, from_name="Nouvelle Eventi", reply_to=doc["email"])
        await raw_db.demo_requests.update_one({"_id": doc["_id"]}, {"$set": {"notifica": {"to": to, "esito": "inviata", "message_id": msg_id, "at": now_iso()}}})
        return msg_id
    except Exception as e:
        await raw_db.demo_requests.update_one({"_id": doc["_id"]}, {"$set": {"notifica": {"to": to, "esito": "errore", "motivo": str(e)[:300], "at": now_iso()}}})
        if raise_errors:
            raise
        return ""


@router.post("/public/demo-requests")
async def create_demo_request(body: DemoIn, request: Request, bg: BackgroundTasks):
    errors = {}
    email = body.email.strip().lower()
    if not body.nome.strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not body.azienda.strip():
        errors["azienda"] = "L'azienda è obbligatoria"
    if not EMAIL_RX.match(email):
        errors["email"] = "Email non valida"
    if not body.consenso_privacy:
        errors["consenso_privacy"] = "Il consenso privacy è obbligatorio"
    if body.settore and body.settore not in SETTORI:
        errors["settore"] = "Settore non valido"
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": errors})
    ip, since = _ip(request), (datetime.now(timezone.utc) - WINDOW).isoformat()
    if await raw_db.rate_limits.count_documents({"ip": ip, "scope": "demo", "at": {"$gt": since}}) >= MAX_REQ:
        raise HTTPException(status_code=429, detail="Troppi tentativi, riprova più tardi")
    await raw_db.rate_limits.insert_one({"ip": ip, "scope": "demo", "at": now_iso(), "expire_at": datetime.now(timezone.utc) + WINDOW})
    doc = {"nome": body.nome.strip()[:80], "cognome": body.cognome.strip()[:80], "azienda": body.azienda.strip()[:120], "email": email[:160],
           "telefono": body.telefono.strip()[:40], "settore": body.settore, "messaggio": body.messaggio.strip()[:3000],
           "consenso_privacy": True, "stato": "nuova", "note": "", "ip": ip, "created_at": now_iso()}
    doc["_id"] = (await raw_db.demo_requests.insert_one(doc)).inserted_id
    bg.add_task(_notify, doc)
    return {"ok": True, "message": "Grazie! Ti contatteremo a breve"}


@router.get("/platform/settings", dependencies=[Depends(require_superadmin)])
async def get_platform_settings():
    doc = await raw_db.platform_settings.find_one({"_id": "platform"}) or {}
    return {"demo_notify_email": await notify_email(), "salvata": bool(doc.get("demo_notify_email")),
            "env": os.environ.get("DEMO_NOTIFY_EMAIL") or "", "predefinita": DEFAULT_NOTIFY}


@router.put("/platform/settings", dependencies=[Depends(require_superadmin)])
async def put_platform_settings(body: PlatformSettingsIn):
    email = body.demo_notify_email.strip().lower()
    if email and not EMAIL_RX.match(email):
        raise HTTPException(status_code=422, detail={"message": "Email non valida", "fields": {"demo_notify_email": "Email non valida"}})
    await raw_db.platform_settings.update_one({"_id": "platform"}, {"$set": {"demo_notify_email": email or None, "updated_at": now_iso()}}, upsert=True)
    return await get_platform_settings()


@router.post("/platform/settings/test-demo-notify", dependencies=[Depends(require_superadmin)])
async def test_demo_notify():
    doc = {"nome": "Test", "cognome": "Notifica", "azienda": "Prova notifica Nouvelle Eventi", "email": "info@studionouvelle.it", "telefono": "",
           "settore": "Altro", "messaggio": "Email di prova della notifica richieste demo.", "stato": "chiusa", "note": "test notifica", "test": True, "created_at": now_iso()}
    doc["_id"] = (await raw_db.demo_requests.insert_one(doc)).inserted_id
    try:
        msg_id = await _notify(doc, raise_errors=True)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Invio non riuscito: {e}")
    finally:
        await raw_db.demo_requests.delete_one({"_id": doc["_id"]})
    return {"ok": True, "to": await notify_email(), "message_id": msg_id}


@router.get("/platform/demo-requests", dependencies=[Depends(require_superadmin)])
async def list_demo_requests(stato: Optional[str] = None):
    flt = {"stato": stato} if stato in STATI else {}
    return [_out(d) for d in await raw_db.demo_requests.find(flt).sort("created_at", -1).to_list(1000)]


@router.patch("/platform/demo-requests/{rid}", dependencies=[Depends(require_superadmin)])
async def update_demo_request(rid: str, body: DemoPatch):
    upd = {}
    if body.stato is not None:
        if body.stato not in STATI:
            raise HTTPException(status_code=422, detail="Stato non valido")
        upd["stato"] = body.stato
    if body.note is not None:
        upd["note"] = body.note.strip()[:2000]
    doc = await raw_db.demo_requests.find_one_and_update({"_id": oid(rid)}, {"$set": {**upd, "updated_at": now_iso()}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Richiesta non trovata")
    return _out(doc)
