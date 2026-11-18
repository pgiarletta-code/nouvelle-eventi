import re
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from core import ROME, db, new_alt_code, new_token, oid, require_admin
from models import Contact, Event, Invitation

router = APIRouter(prefix="/events", tags=["destinatari"], dependencies=[Depends(require_admin)])
BOOL_KEYS = ("consenso_whatsapp", "consenso_newsletter", "lead_senza_appuntamento")
FILTER_KEYS = ("q", "tipo", "sede", "fonte", "nozze_entro", "lead_giorni", "campagna_meta", "collezione_interesse", "provincia",
               "regione", "appuntamento", "evento_precedente", "fascia_valore") + BOOL_KEYS


async def build_contact_query(f: dict) -> dict:
    query: dict = {}
    for key in ("tipo", "sede", "fonte", "campagna_meta", "collezione_interesse", "provincia", "regione", "fascia_valore"):
        if f.get(key):
            query[key] = f[key]
    for key in ("consenso_whatsapp", "consenso_newsletter"):
        if f.get(key):
            query[key] = True
    if f.get("nozze_entro"):
        query["data_nozze"] = {"$ne": None, "$lte": f["nozze_entro"]}
    if f.get("lead_giorni"):
        since = (datetime.now(ROME).date() - timedelta(days=int(f["lead_giorni"]))).isoformat()
        query["tipo"] = "lead"
        query["data_acquisizione"] = {"$ne": None, "$gte": since}
    if f.get("appuntamento") in ("si", "no"):
        query["appuntamento_effettuato"] = True if f["appuntamento"] == "si" else {"$ne": True}
    if f.get("lead_senza_appuntamento"):
        query["tipo"] = "lead"
        query["appuntamento_effettuato"] = {"$ne": True}
    if f.get("evento_precedente"):
        ids = await db.invitations.distinct("contact_id", {"event_id": f["evento_precedente"], "stato": "entrato"})
        query["_id"] = {"$in": [oid(i) for i in ids]}
    if (f.get("q") or "").strip():
        rx = {"$regex": re.escape(f["q"].strip()), "$options": "i"}
        query["$or"] = [{"nome": rx}, {"cognome": rx}, {"email": rx}, {"telefono": rx}]
    return query


def _parse_filters(request: Request) -> dict:
    p = request.query_params
    f = {k: p.get(k) for k in FILTER_KEYS if p.get(k) not in (None, "")}
    for k in BOOL_KEYS:
        f[k] = str(f.get(k, "")).lower() in ("true", "1", "si")
    return f


async def _event(event_id: str) -> Event:
    ev = Event.from_mongo(await db.events.find_one({"_id": oid(event_id)}))
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return ev


@router.get("/{event_id}/candidates")
async def candidates(event_id: str, request: Request):
    await _event(event_id)
    invited = set(await db.invitations.distinct("contact_id", {"event_id": event_id}))
    docs = await db.contacts.find(await build_contact_query(_parse_filters(request))).sort([("cognome", 1), ("nome", 1)]).to_list(5000)
    return [{**Contact.from_mongo(d).out(), "gia_invitato": str(d["_id"]) in invited} for d in docs]


class PreviewIn(BaseModel):
    contact_ids: list[str]
    canale: str = "email"


def _has_consent(c: dict, canale: str) -> bool:
    return bool(c.get("consenso_whatsapp")) if canale == "whatsapp" else bool(c.get("consenso_newsletter"))


async def _analyse(event_id: str, contact_ids: list[str], canale: str) -> list[dict]:
    ids = list(dict.fromkeys(contact_ids))
    docs = {str(d["_id"]): d for d in await db.contacts.find({"_id": {"$in": [oid(i) for i in ids]}}).to_list(5000)}
    invited_ids = set(await db.invitations.distinct("contact_id", {"event_id": event_id}))
    seen: dict = {}
    for c in await db.contacts.find({"_id": {"$in": [oid(i) for i in invited_ids]}}, {"email": 1, "telefono_norm": 1, "nome": 1, "cognome": 1}).to_list(5000):
        for key in (c.get("email"), c.get("telefono_norm")):
            if key:
                seen.setdefault(key, f"{c.get('nome', '')} {c.get('cognome', '')}".strip())
    rows = []
    for cid in ids:
        c = docs.get(cid)
        if not c:
            continue
        name = f"{c.get('nome', '')} {c.get('cognome', '')}".strip()
        gia = cid in invited_ids
        dup = None
        if not gia:
            dup = next((seen[k] for k in (c.get("email"), c.get("telefono_norm")) if k and k in seen), None)
            for key in (c.get("email"), c.get("telefono_norm")):
                if key:
                    seen.setdefault(key, name)
        rows.append({"id": cid, "nome": c.get("nome", ""), "cognome": c.get("cognome", ""), "email": c.get("email"),
                     "telefono": c.get("telefono"), "sede": c.get("sede", ""), "gia_invitato": gia, "duplicato_di": dup,
                     "senza_consenso": not _has_consent(c, canale)})
    return rows


def _counts(rows: list[dict]) -> dict:
    return {"totale": len(rows), "duplicati": sum(1 for r in rows if r["duplicato_di"]),
            "gia_invitati": sum(1 for r in rows if r["gia_invitato"]), "senza_consenso": sum(1 for r in rows if r["senza_consenso"])}


@router.post("/{event_id}/invitations/preview")
async def preview(event_id: str, body: PreviewIn):
    await _event(event_id)
    rows = await _analyse(event_id, body.contact_ids, body.canale)
    return {"contatti": rows, "conteggi": _counts(rows)}


class AddInviteesIn(BaseModel):
    contact_ids: list[str]
    canale_preferito: Optional[str] = None
    session_id: Optional[str] = None
    escludi_senza_consenso: bool = False


async def _insert_invitation(event_id: str, contact_id: str, session_id: Optional[str], canale: Optional[str]) -> None:
    for _ in range(10):
        inv = Invitation(event_id=event_id, contact_id=contact_id, token=new_token(), alt_code=new_alt_code(),
                         session_id=session_id, canale_preferito=canale)
        try:
            await db.invitations.insert_one(inv.to_mongo())
            return
        except DuplicateKeyError as e:
            if "event_contact" in str(e):
                raise
    raise HTTPException(status_code=500, detail="Impossibile generare un codice univoco")


@router.post("/{event_id}/invitations")
async def add_invitees(event_id: str, body: AddInviteesIn):
    ev = await _event(event_id)
    if body.session_id and body.session_id not in {s["id"] for s in ev.sessioni}:
        raise HTTPException(status_code=422, detail="Sessione non valida")
    canale = body.canale_preferito if body.canale_preferito in ("email", "whatsapp") else None
    rows = await _analyse(event_id, body.contact_ids, canale or "email")
    created = already = dups = no_consent = 0
    for r in rows:
        if r["gia_invitato"]:
            already += 1
        elif r["duplicato_di"]:
            dups += 1
        elif body.escludi_senza_consenso and r["senza_consenso"]:
            no_consent += 1
        else:
            try:
                await _insert_invitation(event_id, r["id"], body.session_id, canale)
                created += 1
            except DuplicateKeyError:
                already += 1
    parts = [f"{created} invitati aggiunti"]
    if already:
        parts.append(f"{already} già invitati esclusi")
    if dups:
        parts.append(f"{dups} duplicati esclusi")
    if no_consent:
        parts.append(f"{no_consent} senza consenso esclusi")
    return {"creati": created, "esclusi": already, "duplicati": dups, "senza_consenso": no_consent, "message": " · ".join(parts),
            "esclusi_message": f"{already} già invitati esclusi" if already else ""}
