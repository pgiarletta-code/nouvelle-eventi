import io
import re
from datetime import datetime
from typing import Optional

import qrcode
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

from capacity import CLOSED, check_fit, event_lock, occupancy, process_waitlist, queue_position, seats_left
from core import EVENT_STATI, TIPOLOGIE, db, public_ctx, tenant_slug, invite_link, normalize_phone, now_iso, oid
from models import Event, Invitation
from routes_events import event_counters
from storage import get_object
from templates import ics, landing_text, session_label, session_of

router = APIRouter(tags=["pubblico"], dependencies=[Depends(public_ctx)])


async def _load(token: str) -> tuple[Invitation, Event, dict]:
    doc = await db.invitations.find_one({"token": token})
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    inv = Invitation.from_mongo(doc)
    ev = Event.from_mongo(await db.events.find_one({"_id": oid(inv.event_id)}))
    if not ev:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    contact = await db.contacts.find_one({"_id": oid(inv.contact_id)}) or {}
    return inv, ev, contact


async def _public(inv: Invitation, ev: Event, contact: dict) -> dict:
    open_ = ev.stato not in CLOSED
    show_pass = inv.stato in ("confermato", "entrato")
    total, per = await occupancy(ev.id, inv.id)
    left = seats_left(ev, total, per)
    now = now_iso()
    s = session_of(ev.to_mongo(), inv.out())
    return {
        "ospite": {"nome": contact.get("nome", ""), "cognome": contact.get("cognome", "")},
        "contatto": {"email": contact.get("email") or "", "telefono": contact.get("telefono") or "", "data_nozze": contact.get("data_nozze") or ""},
        "stato": inv.stato, "accompagnatori": inv.accompagnatori, "entrato_at": inv.entrato_at,
        "show_pass": show_pass, "alt_code": inv.alt_code if show_pass else None,
        "qr_url": f"/api/public/invitations/{inv.token}/qr.png" if show_pass else None,
        "session_id": inv.session_id, "sessione": session_label(s) or None,
        "sessioni": [{"id": x["id"], "nome": x["nome"], "inizio": x["inizio"], "fine": x["fine"], "label": session_label(x),
                      "posti_disponibili": left.get(x["id"])} for x in sorted(ev.sessioni, key=lambda y: y["inizio"])],
        "posti_evento": left["_evento"],
        "posizione_attesa": await queue_position(inv.to_mongo() | {"event_id": inv.event_id}),
        "offerta_scadenza": inv.offerta_scadenza if inv.stato == "in_attesa" and (inv.offerta_scadenza or "") > now else None,
        "annullato_motivo": inv.annullato_motivo,
        "landing_testo": landing_text(contact, ev.to_mongo(), inv.out()),
        "assistenza": [{"messaggio": r["messaggio"], "at": r["at"]} for r in inv.richieste_assistenza],
        "can_confirm": open_ and inv.stato != "entrato",
        "can_cancel": open_ and inv.stato not in ("annullato", "entrato"),
        "evento": {
            "nome": ev.nome, "tipologia": ev.tipologia, "tipologia_label": TIPOLOGIE.get(ev.tipologia, ("Evento",))[0],
            "descrizione": ev.descrizione, "sede": ev.sede, "indirizzo": ev.indirizzo, "data_inizio": ev.data_inizio,
            "data_fine": ev.data_fine, "istruzioni": ev.istruzioni, "contatti_organizzativi": ev.contatti_organizzativi,
            "link_mappa": ev.link_mappa, "stato": ev.stato, "stato_label": EVENT_STATI.get(ev.stato),
            "cover_url": f"/api/files/{ev.cover_path}" if ev.cover_path else None,
        },
    }


async def _reload(token: str) -> dict:
    return await _public(*await _load(token))


@router.get("/public/invitations/{token}")
async def get_invitation(token: str):
    return await _reload(token)


class ConfirmIn(BaseModel):
    accompagnatori: int = Field(0, ge=0, le=5)
    session_id: Optional[str] = None


def _guard(inv: Invitation, ev: Event, verb: str = "Conferma") -> None:
    if ev.stato in CLOSED:
        raise HTTPException(status_code=409, detail=f"{verb} non disponibile: {EVENT_STATI[ev.stato].lower()}")
    if inv.stato == "entrato":
        raise HTTPException(status_code=409, detail="Ingresso già registrato")


def _session_choice(ev: Event, session_id: Optional[str]) -> Optional[str]:
    if not ev.sessioni:
        return None
    if not session_id:
        raise HTTPException(status_code=422, detail={"message": "Seleziona una sessione", "code": "sessione_richiesta"})
    if session_id not in {s["id"] for s in ev.sessioni}:
        raise HTTPException(status_code=422, detail="Sessione non valida")
    return session_id


@router.post("/public/invitations/{token}/confirm")
async def confirm(token: str, body: ConfirmIn):
    inv, ev, _ = await _load(token)
    _guard(inv, ev)
    sid = _session_choice(ev, body.session_id)
    async with event_lock(ev.id):
        fresh = Invitation.from_mongo(await db.invitations.find_one({"_id": oid(inv.id)}))
        _guard(fresh, ev)
        await check_fit(ev, fresh.id, sid, body.accompagnatori)
        await db.invitations.update_one({"_id": oid(inv.id), "stato": {"$ne": "entrato"}}, {"$set": {
            "stato": "confermato", "accompagnatori": body.accompagnatori, "session_id": sid,
            "confermato_at": fresh.confermato_at if fresh.stato == "confermato" and fresh.confermato_at else now_iso(),
            "annullato_at": None, "annullato_motivo": None, "attesa_dal": None, "offerta_scadenza": None}})
    if fresh.stato == "confermato" and (fresh.session_id != sid or fresh.accompagnatori > body.accompagnatori):
        await process_waitlist(ev.id)
    return await _reload(token)


@router.post("/public/invitations/{token}/waitlist")
async def join_waitlist(token: str, body: ConfirmIn):
    inv, ev, _ = await _load(token)
    _guard(inv, ev, "Lista d'attesa")
    if inv.stato == "confermato":
        raise HTTPException(status_code=409, detail="Partecipazione già confermata")
    sid = _session_choice(ev, body.session_id)
    try:
        await check_fit(ev, inv.id, sid, body.accompagnatori)
    except HTTPException:
        pass
    else:
        raise HTTPException(status_code=409, detail="Ci sono ancora posti disponibili: confermi direttamente la partecipazione")
    await db.invitations.update_one({"_id": oid(inv.id), "stato": {"$nin": ["entrato", "confermato"]}}, {"$set": {
        "stato": "in_attesa", "attesa_dal": now_iso(), "session_id": sid, "accompagnatori": body.accompagnatori,
        "offerta_scadenza": None, "annullato_motivo": None}})
    await process_waitlist(ev.id)
    return await _reload(token)


@router.post("/public/invitations/{token}/cancel")
async def cancel(token: str):
    inv, ev, _ = await _load(token)
    _guard(inv, ev, "Operazione")
    await db.invitations.update_one({"_id": oid(inv.id), "stato": {"$ne": "entrato"}},
                                    {"$set": {"stato": "annullato", "annullato_at": now_iso(), "annullato_motivo": None,
                                              "attesa_dal": None, "offerta_scadenza": None}})
    if inv.stato in ("confermato", "in_attesa"):
        await process_waitlist(ev.id)
    return await _reload(token)


@router.get("/public/invitations/{token}/calendar.ics")
async def calendar(token: str):
    inv, ev, contact = await _load(token)
    return Response(content=ics(contact, ev.to_mongo(), inv.out()), media_type="text/calendar; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{ev.codice}.ics"'})


class AssistenzaIn(BaseModel):
    messaggio: str = Field(..., max_length=1000)


@router.post("/public/invitations/{token}/assistenza")
async def assistenza(token: str, body: AssistenzaIn):
    inv, _, _ = await _load(token)
    text = body.messaggio.strip()
    if not text:
        raise HTTPException(status_code=422, detail="Scrivi un messaggio")
    if len(inv.richieste_assistenza) >= 10:
        raise HTTPException(status_code=429, detail="Hai già inviato molte richieste: l'atelier ti contatterà a breve")
    await db.invitations.update_one({"_id": oid(inv.id)}, {"$push": {"richieste_assistenza": {"messaggio": text, "at": now_iso(), "gestita": False}}})
    return await _reload(token)


class DatiIn(BaseModel):
    email: Optional[str] = None
    telefono: Optional[str] = None
    data_nozze: Optional[str] = None


EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.post("/public/invitations/{token}/dati")
async def update_dati(token: str, body: DatiIn):
    inv, _, contact = await _load(token)
    new = {}
    if body.email is not None:
        email = body.email.strip().lower()
        if email and not EMAIL_RX.match(email):
            raise HTTPException(status_code=422, detail={"message": "Email non valida", "fields": {"email": "Email non valida"}})
        new["email"] = email or None
    if body.telefono is not None:
        tel = body.telefono.strip()
        if tel and len(re.sub(r"\D", "", tel)) < 6:
            raise HTTPException(status_code=422, detail={"message": "Telefono non valido", "fields": {"telefono": "Telefono non valido"}})
        new["telefono"] = tel or None
    if body.data_nozze is not None:
        d = body.data_nozze.strip()
        if d:
            try:
                datetime.strptime(d, "%Y-%m-%d")
            except ValueError:
                raise HTTPException(status_code=422, detail={"message": "Data non valida", "fields": {"data_nozze": "Data non valida"}})
        new["data_nozze"] = d or None
    if not (new.get("email", contact.get("email")) or new.get("telefono", contact.get("telefono"))):
        raise HTTPException(status_code=422, detail="Inserisci almeno email o telefono")
    changes = [{"at": now_iso(), "campo": k, "da": contact.get(k) or "", "a": v or "", "fonte": "Pagina invito"}
               for k, v in new.items() if (contact.get(k) or None) != v]
    if changes:
        update = {k: v for k, v in new.items()}
        if "telefono" in new:
            update["telefono_norm"] = normalize_phone(new["telefono"])
        update["updated_at"] = now_iso()
        await db.contacts.update_one({"_id": oid(inv.contact_id)}, {"$set": update, "$push": {"modifiche": {"$each": changes}}})
    return {**await _reload(token), "modifiche": len(changes)}


@router.get("/public/invitations/{token}/qr.png")
async def qr_png(token: str):
    if not await db.invitations.find_one({"token": token}, {"_id": 1}):
        raise HTTPException(status_code=404, detail="Invito non trovato")
    img = qrcode.make(invite_link(token), box_size=10, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Response(content=buf.getvalue(), media_type="image/png",
                    headers={"Content-Disposition": 'inline; filename="invito-qr.png"', "Cache-Control": "public, max-age=86400"})


@router.get("/files/{path:path}")
async def get_file(path: str):
    record = await db.files.find_one({"storage_path": path, "is_deleted": False})
    if not record:
        raise HTTPException(status_code=404, detail="File non trovato")
    try:
        data, ctype = await get_object(path)
    except Exception:
        raise HTTPException(status_code=502, detail="File non disponibile")
    return Response(content=data, media_type=record.get("content_type") or ctype, headers={"Cache-Control": "public, max-age=86400"})


__all__ = ["router", "event_counters"]


@router.get("/public/resolve")
@router.get("/public/resolve/{token}")
async def resolve_tenant(request: Request, codice: Optional[str] = None):
    """Legacy links: returns the tenant slug for host/token/event code (default Atelier Signore)."""
    from core import raw_db
    explicit = request.headers.get("X-Tenant-Slug") or request.path_params.get("token")
    if codice and not explicit:
        tids = await raw_db.events.distinct("tenant_id", {"codice": codice.strip().upper()})
        active = await raw_db.tenants.find({"_id": {"$in": [oid(t) for t in tids]}, "stato": "attivo"}).to_list(10)
        if len(active) == 1:
            return {"slug": active[0]["slug"]}
    return {"slug": tenant_slug()}


@router.get("/public/wordmark.svg")
async def wordmark():
    """Neutral text logo for tenants without an uploaded logo."""
    from html import escape
    from settings_service import get_settings
    s = await get_settings()
    name = s["nome"].upper()
    w = max(160, len(name) * 24 + 20)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="80" viewBox="0 0 {w} 80"><text x="{w // 2}" y="50" text-anchor="middle" '
           f'font-family="Jost, Futura, Century Gothic, Arial, sans-serif" font-size="30" letter-spacing="4" fill="{s["colore_primario"]}">{escape(name)}</text></svg>')
    return Response(content=svg, media_type="image/svg+xml", headers={"Cache-Control": "public, max-age=300"})
