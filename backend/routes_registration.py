import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

from capacity import CLOSED, check_fit, event_lock, occupancy, process_waitlist, seats_left
from channels import CHANNELS
from core import public_ctx, tenant_slug, FONTI, ROME, TIPOLOGIE, db, new_alt_code, new_token, normalize_phone, now_iso, oid
from models import Contact, Event, Invitation
from pymongo.errors import DuplicateKeyError
from templates import session_label

router = APIRouter(prefix="/public/iscrizione", tags=["iscrizione pubblica"], dependencies=[Depends(public_ctx)])
EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RATE_MAX, RATE_WINDOW = 10, timedelta(minutes=10)
CHIUSE = "Iscrizioni chiuse"
SEDI = ["Casagiove", "Napoli"]


def _ip(request: Request) -> str:
    for h in ("cf-connecting-ip", "x-real-ip"):
        if request.headers.get(h):
            return request.headers[h].strip()
    fwd = [x.strip() for x in request.headers.get("x-forwarded-for", "").split(",") if x.strip()]
    return fwd[-1] if fwd else (request.client.host if request.client else "sconosciuto")


async def _rate_limit(request: Request, scope: str):
    ip = _ip(request)
    since = (datetime.now(timezone.utc) - RATE_WINDOW).isoformat()
    if await db.rate_limits.count_documents({"ip": ip, "scope": scope, "at": {"$gt": since}}) >= RATE_MAX:
        raise HTTPException(status_code=429, detail="Troppi tentativi, riprova più tardi")
    await db.rate_limits.insert_one({"ip": ip, "scope": scope, "at": now_iso(), "expire_at": datetime.now(timezone.utc) + RATE_WINDOW})


async def _event(codice: str) -> Event:
    ev = Event.from_mongo(await db.events.find_one({"codice": codice.upper()}))
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return ev


def _open(ev: Event) -> bool:
    return bool(ev.iscrizione_pubblica) and ev.stato not in CLOSED


@router.get("/{codice}")
async def registration_info(codice: str):
    ev = await _event(codice)
    total, per = await occupancy(ev.id)
    left = seats_left(ev, total, per)
    return {"aperta": _open(ev), "messaggio": None if _open(ev) else CHIUSE, "sedi": SEDI if tenant_slug() == "atelier-signore" else [], "evento": {
        "nome": ev.nome, "codice": ev.codice, "tipologia_label": TIPOLOGIE.get(ev.tipologia, ("Evento",))[0], "descrizione": ev.descrizione,
        "sede": ev.sede, "indirizzo": ev.indirizzo, "data_inizio": ev.data_inizio, "data_fine": ev.data_fine,
        "cover_url": f"/api/files/{ev.cover_path}" if ev.cover_path else None},
        "posti_evento": left["_evento"],
        "sessioni": [{"id": s["id"], "nome": s["nome"], "label": session_label(s), "posti_disponibili": left.get(s["id"])}
                     for s in sorted(ev.sessioni, key=lambda x: x["inizio"])]}


class IscrizioneIn(BaseModel):
    nome: str = ""
    cognome: str = ""
    email: str = ""
    telefono: str = ""
    data_nozze: Optional[str] = None
    sede: str = ""
    session_id: Optional[str] = None
    accompagnatori: int = 0
    consenso_privacy: bool = False
    consenso_whatsapp: bool = False
    consenso_newsletter: bool = False
    fonte: str = ""
    campagna: str = ""
    lista_attesa: bool = False


def _validate(ev: Event, b: IscrizioneIn) -> dict:
    errors = {}
    if not b.nome.strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not b.cognome.strip():
        errors["cognome"] = "Il cognome è obbligatorio"
    if not EMAIL_RX.match(b.email.strip()):
        errors["email"] = "Inserisci un'email valida"
    if b.telefono.strip() and len(re.sub(r"\D", "", b.telefono)) < 6:
        errors["telefono"] = "Telefono non valido"
    if b.data_nozze:
        try:
            datetime.strptime(b.data_nozze, "%Y-%m-%d")
        except ValueError:
            errors["data_nozze"] = "Data non valida"
    if not 0 <= b.accompagnatori <= 5:
        errors["accompagnatori"] = "Massimo 5 accompagnatori"
    if ev.sessioni and b.session_id not in {s["id"] for s in ev.sessioni}:
        errors["session_id"] = "Seleziona una sessione"
    if not b.consenso_privacy:
        errors["consenso_privacy"] = "Devi accettare l'informativa privacy"
    if errors:
        msg = errors["consenso_privacy"] if list(errors) == ["consenso_privacy"] else "Correggi i campi evidenziati"
        raise HTTPException(status_code=422, detail={"message": msg, "fields": errors})
    return {"email": b.email.strip().lower(), "telefono": b.telefono.strip() or None, "tel_norm": normalize_phone(b.telefono.strip() or None)}


async def _contact(b: IscrizioneIn, email: str, telefono: Optional[str], tel_norm: Optional[str]) -> dict:
    ors = [{"email": email}] + ([{"telefono_norm": tel_norm}] if tel_norm else [])
    existing = await db.contacts.find_one({"$or": ors})
    if existing:
        fill = {k: v for k, v in (("telefono", telefono), ("telefono_norm", tel_norm), ("data_nozze", b.data_nozze or None), ("sede", b.sede),
                                  ("email", email)) if v and not existing.get(k)}
        fill.update({k: True for k in ("consenso_whatsapp", "consenso_newsletter") if getattr(b, k)})
        if fill:
            await db.contacts.update_one({"_id": existing["_id"]}, {"$set": {**fill, "updated_at": now_iso()}})
        return existing
    fonte = b.fonte.strip().lower()
    c = Contact(nome=b.nome.strip(), cognome=b.cognome.strip(), email=email, telefono=telefono, telefono_norm=tel_norm, tipo="lead",
                fonte=fonte if fonte in FONTI else "landing_page", campagna_meta=b.campagna.strip()[:120], sede=b.sede.strip(),
                data_nozze=b.data_nozze or None, consenso_whatsapp=b.consenso_whatsapp, consenso_newsletter=b.consenso_newsletter,
                data_acquisizione=datetime.now(ROME).date().isoformat(),
                modifiche=[{"at": now_iso(), "campo": "creazione", "da": "", "a": "", "fonte": "Modulo di iscrizione pubblico"}])
    doc = c.to_mongo()
    doc["_id"] = (await db.contacts.insert_one(doc)).inserted_id
    return doc


async def _send_invite(inv_id: str) -> Optional[str]:
    inv = await db.invitations.find_one({"_id": oid(inv_id)})
    contact = await db.contacts.find_one({"_id": oid(inv["contact_id"])}) or {}
    event = await db.events.find_one({"_id": oid(inv["event_id"])}) or {}
    error, msg_id = await CHANNELS["email"].send(contact, event, inv)
    now = now_iso()
    entry = {"canale": "email", "tipo": "invito", "at": now, "esito": "errore" if error else "inviato", "motivo": error, "message_id": msg_id}
    await db.invitations.update_one({"_id": inv["_id"]}, {"$set": {"canale": "email", "stato_invio": "errore" if error else "inviato", "errore_motivo": error,
                                                                   **({} if error else {"data_invio": now})}, "$push": {"invii": entry}})
    return error


@router.post("/{codice}")
async def register(codice: str, body: IscrizioneIn, request: Request, tasks: BackgroundTasks):
    await _rate_limit(request, "iscrizione")
    ev = await _event(codice)
    if not _open(ev):
        raise HTTPException(status_code=409, detail={"message": CHIUSE, "code": "chiuse"})
    v = _validate(ev, body)
    contact = await _contact(body, v["email"], v["telefono"], v["tel_norm"])
    cid = str(contact["_id"])
    sid = body.session_id if ev.sessioni else None
    utm = {"fonte": body.fonte.strip()[:60], "campagna": body.campagna.strip()[:120]}
    async with event_lock(ev.id):
        existing = await db.invitations.find_one({"event_id": ev.id, "contact_id": cid})
        if existing and existing["stato"] != "annullato":
            raise HTTPException(status_code=409, detail={"message": "Sei già iscritto a questo evento", "code": "gia_iscritto"})
        try:
            await check_fit(ev, str(existing["_id"]) if existing else None, sid, body.accompagnatori)
            stato = "confermato"
        except HTTPException as e:
            if not body.lista_attesa:
                raise HTTPException(status_code=409, detail={**e.detail, "message": f"{e.detail['message']}: puoi iscriverti alla lista d'attesa"})
            stato = "in_attesa"
        now = now_iso()
        fields = {"stato": stato, "accompagnatori": body.accompagnatori, "session_id": sid, "origine": "modulo_pubblico", "utm": utm,
                  "confermato_at": now if stato == "confermato" else None, "attesa_dal": now if stato == "in_attesa" else None,
                  "annullato_at": None, "annullato_motivo": None, "offerta_scadenza": None}
        if existing:
            await db.invitations.update_one({"_id": existing["_id"]}, {"$set": fields})
            inv_id, token = str(existing["_id"]), existing["token"]
        else:
            for _ in range(5):
                inv = Invitation(event_id=ev.id, contact_id=cid, token=new_token(), alt_code=new_alt_code(), **fields)
                try:
                    inv_id, token = str((await db.invitations.insert_one(inv.to_mongo())).inserted_id), inv.token
                    break
                except DuplicateKeyError as e:
                    if "event_contact" in str(e):
                        raise HTTPException(status_code=409, detail={"message": "Sei già iscritto a questo evento", "code": "gia_iscritto"})
    if stato == "in_attesa":
        await process_waitlist(ev.id)
    if stato == "confermato":
        tasks.add_task(_send_invite, inv_id)
    return {"token": token, "stato": stato, "email_in_invio": stato == "confermato"}


class ReinviaIn(BaseModel):
    email: str = ""
    telefono: str = ""


@router.post("/{codice}/reinvia")
async def resend_link(codice: str, body: ReinviaIn, request: Request, tasks: BackgroundTasks):
    await _rate_limit(request, "reinvio")
    ev = await _event(codice)
    email, tel_norm = body.email.strip().lower(), normalize_phone(body.telefono.strip() or None)
    ors = ([{"email": email}] if email else []) + ([{"telefono_norm": tel_norm}] if tel_norm else [])
    contact = await db.contacts.find_one({"$or": ors}) if ors else None
    inv = await db.invitations.find_one({"event_id": ev.id, "contact_id": str(contact["_id"])}) if contact else None
    msg = "Se l'iscrizione esiste, abbiamo inviato di nuovo il link personale alla Sua email."
    if inv and contact.get("email") and inv["stato"] != "annullato":
        tasks.add_task(_send_invite, str(inv["_id"]))
    return {"message": msg}
