import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from core import EVENT_STATI, ROME, db, new_alt_code, new_token, normalize_phone, now_iso, oid, require_staff
from models import Anomaly, CheckinLog, Contact, Invitation
from templates import session_label, session_of

router = APIRouter(prefix="/checkin", tags=["check-in"], dependencies=[Depends(require_staff)])
WINDOW = timedelta(minutes=30)
MESSAGES = {"valido": "Accesso autorizzato", "gia_utilizzato": "Invito già utilizzato", "non_valido": "Invito non valido",
            "evento_diverso": "Evento diverso", "annullato": "Invito annullato", "sessione_errata": "Sessione errata",
            "non_autorizzato": "Partecipante non autorizzato", "uscita_registrata": "Uscita registrata",
            "nessun_ingresso": "Nessun ingresso registrato", "gia_uscito": "Uscita già registrata"}
ANOMALIE = {"qr_illeggibile": "QR illeggibile", "persona_diversa": "Persona diversa", "comportamento": "Comportamento", "altro": "Altro"}


async def checkin_stats(event_id: str) -> dict:
    entrati = await db.invitations.count_documents({"event_id": event_id, "stato": "entrato"})
    presenti = await db.invitations.count_documents({"event_id": event_id, "stato": "entrato", "uscito_at": None})
    confermati = await db.invitations.count_documents({"event_id": event_id, "stato": {"$in": ["confermato", "entrato"]}, "fuori_lista": {"$ne": True}})
    return {"entrati": entrati, "confermati": confermati, "presenti": presenti}


def access_entry(punto: Optional[str], user: dict, tipo: str, fuori_fascia=False, manual=False, fuori_lista=False, at=None) -> dict:
    return {"ingresso_at": at or now_iso(), "uscita_at": None, "punto": punto, "operatore": user["name"] or user["email"],
            "operatore_id": user["id"], "tipo": tipo, "fuori_fascia": fuori_fascia, "autorizzato_manualmente": manual,
            "fuori_lista": fuori_lista}


def legacy_accessi(inv: dict) -> list[dict]:
    if inv.get("accessi"):
        return inv["accessi"]
    if not inv.get("entrato_at"):
        return []
    return [{"ingresso_at": inv["entrato_at"], "uscita_at": inv.get("uscito_at"), "punto": inv.get("checkin_punto_accesso"),
             "operatore": inv.get("checkin_operatore"), "tipo": "primo_accesso", "fuori_fascia": inv.get("checkin_fuori_fascia", False),
             "autorizzato_manualmente": inv.get("checkin_autorizzato_manualmente", False), "fuori_lista": inv.get("fuori_lista", False)}]


async def _event(event_id: str) -> dict:
    ev = await db.events.find_one({"_id": oid(event_id)})
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return ev


def _punto(ev: dict, value: Optional[str]) -> Optional[str]:
    punti = ev.get("punti_accesso") or []
    if not punti:
        return None
    if not value:
        return punti[0]
    if value not in punti:
        raise HTTPException(status_code=422, detail="Punto di accesso non valido")
    return value


@router.get("/events")
async def checkin_events():
    docs = await db.events.find({"stato": {"$ne": "evento_archiviato"}}).sort("data_inizio", -1).to_list(200)
    return [{"id": str(d["_id"]), "nome": d["nome"], "codice": d["codice"], "sede": d.get("sede", ""),
             "data_inizio": d.get("data_inizio"), "stato": d["stato"], "stato_label": EVENT_STATI.get(d["stato"]),
             "punti_accesso": d.get("punti_accesso") or [], "checkout_attivo": bool(d.get("checkout_attivo"))} for d in docs]


@router.get("/events/{event_id}/stats")
async def stats(event_id: str):
    return await checkin_stats(event_id)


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
             "uscito_at": i.get("uscito_at"), "bloccato": bool(i.get("bloccato")), "fuori_lista": bool(i.get("fuori_lista")),
             "alt_code": i["alt_code"], "sessione": session_label(session_of(ev, i)) or None} for i in invs]


class CheckinIn(BaseModel):
    event_id: str
    valore: Optional[str] = None
    invitation_id: Optional[str] = None
    metodo: str = "codice"
    forza: bool = False
    modalita: str = "ingresso"
    punto_accesso: Optional[str] = None


def _session_check(ev: dict, inv: Invitation) -> tuple[Optional[str], bool, Optional[dict]]:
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


async def _checkout(inv: Invitation, user: dict) -> tuple[str, Invitation]:
    if inv.stato != "entrato":
        return "nessun_ingresso", inv
    if inv.uscito_at:
        return "gia_uscito", inv
    now = now_iso()
    accessi = [dict(a) for a in legacy_accessi(inv.out())]
    accessi[-1].update(uscita_at=now, uscita_operatore=user["name"] or user["email"])
    updated = await db.invitations.find_one_and_update({"_id": oid(inv.id), "stato": "entrato", "uscito_at": None},
                                                       {"$set": {"uscito_at": now, "accessi": accessi}}, return_document=True)
    if not updated:
        return "gia_uscito", Invitation.from_mongo(await db.invitations.find_one({"_id": oid(inv.id)}))
    return "uscita_registrata", Invitation.from_mongo(updated)


async def _first_entry(ev: dict, inv: Invitation, body: CheckinIn, user: dict, punto, ua: str, result: dict) -> tuple[str, Invitation]:
    blocking, fuori_fascia, booked = _session_check(ev, inv)
    if booked:
        result["sessione_prenotata"] = session_label(booked)
    if blocking and not body.forza:
        result["invitation_id"] = inv.id
        return blocking, inv
    manual = bool(blocking and body.forza)
    now = now_iso()
    updated = await db.invitations.find_one_and_update(
        {"_id": oid(inv.id), "stato": {"$nin": ["annullato", "entrato"]}, "bloccato": {"$ne": True}},
        {"$set": {"stato": "entrato", "entrato_at": now, "checkin_operatore": user["name"] or user["email"],
                  "checkin_operatore_id": user["id"], "checkin_user_agent": ua, "checkin_metodo": body.metodo,
                  "checkin_fuori_fascia": fuori_fascia, "checkin_autorizzato_manualmente": manual,
                  "checkin_punto_accesso": punto, "uscito_at": None},
         "$push": {"accessi": access_entry(punto, user, "primo_accesso", fuori_fascia, manual, inv.fuori_lista, now)}},
        return_document=True)
    if updated:
        result.update(fuori_fascia=fuori_fascia, autorizzato_manualmente=manual)
        return "valido", Invitation.from_mongo(updated)
    fresh = Invitation.from_mongo(await db.invitations.find_one({"_id": oid(inv.id)}))
    esito = "gia_utilizzato" if fresh.stato == "entrato" else "non_autorizzato" if fresh.bloccato else "annullato"
    if esito == "gia_utilizzato":
        await db.invitations.update_one({"_id": oid(inv.id)}, {"$inc": {"tentativi_ripetuti": 1}})
    return esito, fresh


async def _reentry(inv: Invitation, user: dict, punto, result: dict) -> tuple[str, Invitation]:
    updated = await db.invitations.find_one_and_update(
        {"_id": oid(inv.id), "stato": "entrato", "uscito_at": {"$ne": None}},
        {"$set": {"uscito_at": None, "accesso_ripetuto": True, "checkin_punto_accesso": punto},
         "$push": {"accessi": access_entry(punto, user, "accesso_ripetuto", fuori_lista=inv.fuori_lista)}}, return_document=True)
    if updated:
        result["accesso_ripetuto"] = True
        return "valido", Invitation.from_mongo(updated)
    await db.invitations.update_one({"_id": oid(inv.id)}, {"$inc": {"tentativi_ripetuti": 1}})
    return "gia_utilizzato", inv


@router.post("")
async def checkin(body: CheckinIn, request: Request, user: dict = Depends(require_staff)):
    ev = await _event(body.event_id)
    if body.modalita not in ("ingresso", "uscita"):
        raise HTTPException(status_code=422, detail="Modalità non valida")
    if body.modalita == "uscita" and not ev.get("checkout_attivo"):
        raise HTTPException(status_code=422, detail="Check-out non attivo per questo evento")
    punto = _punto(ev, body.punto_accesso)
    ua = request.headers.get("user-agent", "")[:300]
    inv = await _find(body)
    result: dict = {"modalita": body.modalita, "punto_accesso": punto}
    if not inv:
        esito = "non_valido"
    elif inv.event_id != body.event_id:
        esito = "evento_diverso"
        other = await db.events.find_one({"_id": oid(inv.event_id)}, {"nome": 1})
        result["altro_evento"] = other["nome"] if other else None
    elif body.modalita == "uscita":
        esito, inv = await _checkout(inv, user)
    elif inv.bloccato:
        esito = "non_autorizzato"
    elif inv.stato == "annullato":
        esito = "annullato"
    elif inv.stato == "entrato" and inv.uscito_at:
        esito, inv = await _reentry(inv, user, punto, result)
    elif inv.stato == "entrato":
        esito = "gia_utilizzato"
        await db.invitations.update_one({"_id": oid(inv.id)}, {"$inc": {"tentativi_ripetuti": 1}})
    else:
        esito, inv = await _first_entry(ev, inv, body, user, punto, ua, result)
    if inv and esito not in ("non_valido", "evento_diverso"):
        contact = await db.contacts.find_one({"_id": oid(inv.contact_id)}) or {}
        result.update(ospite=f"{contact.get('nome', '')} {contact.get('cognome', '')}".strip(), invitation_id=inv.id,
                      accompagnatori=inv.accompagnatori, entrato_at=inv.entrato_at, uscito_at=inv.uscito_at,
                      operatore_ingresso=inv.checkin_operatore, stato_precedente=inv.stato, fuori_lista=inv.fuori_lista)
    log = CheckinLog(event_id=body.event_id, invitation_id=inv.id if inv else None, contact_id=inv.contact_id if inv else None,
                     esito=esito, valore=(body.valore or body.invitation_id or "")[:200], metodo=body.metodo,
                     operatore=user["name"] or user["email"], operatore_id=user["id"], user_agent=ua,
                     fuori_fascia=bool(result.get("fuori_fascia")), autorizzato_manualmente=bool(result.get("autorizzato_manualmente")),
                     modalita=body.modalita, punto_accesso=punto, accesso_ripetuto=bool(result.get("accesso_ripetuto")))
    await db.checkin_logs.insert_one(log.to_mongo())
    return {"esito": esito, "messaggio": MESSAGES[esito], **result, "stats": await checkin_stats(body.event_id)}


class NotaIn(BaseModel):
    invitation_id: str
    testo: str


@router.post("/note")
async def add_note(body: NotaIn, user: dict = Depends(require_staff)):
    testo = body.testo.strip()
    if not testo:
        raise HTTPException(status_code=422, detail="Scrivi il testo della nota")
    nota = {"testo": testo[:1000], "at": now_iso(), "operatore": user["name"] or user["email"]}
    doc = await db.invitations.find_one_and_update({"_id": oid(body.invitation_id)}, {"$push": {"note_checkin": nota}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return {"ok": True, "note_checkin": doc["note_checkin"]}


class AnomaliaIn(BaseModel):
    event_id: str
    invitation_id: Optional[str] = None
    tipo: str
    testo: str = ""


@router.post("/anomalie")
async def add_anomaly(body: AnomaliaIn, user: dict = Depends(require_staff)):
    await _event(body.event_id)
    if body.tipo not in ANOMALIE:
        raise HTTPException(status_code=422, detail="Tipo di anomalia non valido")
    if body.tipo == "altro" and not body.testo.strip():
        raise HTTPException(status_code=422, detail="Descrivi l'anomalia")
    ospite = ""
    if body.invitation_id:
        inv = await db.invitations.find_one({"_id": oid(body.invitation_id), "event_id": body.event_id})
        if not inv:
            raise HTTPException(status_code=404, detail="Invito non trovato")
        c = await db.contacts.find_one({"_id": oid(inv["contact_id"])}) or {}
        ospite = f"{c.get('nome', '')} {c.get('cognome', '')}".strip()
    a = Anomaly(event_id=body.event_id, invitation_id=body.invitation_id, tipo=body.tipo, testo=body.testo.strip()[:1000],
                ospite=ospite, operatore=user["name"] or user["email"], operatore_id=user["id"])
    a.id = str((await db.anomalies.insert_one(a.to_mongo())).inserted_id)
    return {**a.out(), "tipo_label": ANOMALIE[a.tipo], "message": "Anomalia segnalata"}


class FuoriListaIn(BaseModel):
    event_id: str
    nome: str = ""
    cognome: str = ""
    telefono: Optional[str] = None
    email: Optional[str] = None
    accompagnatori: int = 0
    nota: str = ""
    punto_accesso: Optional[str] = None


async def _match_contact(email: Optional[str], tel_norm: Optional[str]) -> Optional[dict]:
    ors = ([{"email": email}] if email else []) + ([{"telefono_norm": tel_norm}] if tel_norm else [])
    return await db.contacts.find_one({"$or": ors}, sort=[("tipo", 1)]) if ors else None


@router.post("/fuori-lista")
async def register_unlisted(body: FuoriListaIn, request: Request, user: dict = Depends(require_staff)):
    if not user["puo_fuori_lista"]:
        raise HTTPException(status_code=403, detail="Non sei autorizzato a registrare ospiti fuori lista")
    ev = await _event(body.event_id)
    punto = _punto(ev, body.punto_accesso)
    email = (body.email or "").strip().lower() or None
    telefono = (body.telefono or "").strip() or None
    tel_norm = normalize_phone(telefono)
    errors = {}
    if not body.nome.strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not email and not tel_norm:
        errors["contatto"] = "Inserisci almeno email o telefono"
    if not 0 <= body.accompagnatori <= 10:
        errors["accompagnatori"] = "Numero di accompagnatori non valido"
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": errors})
    contact = await _match_contact(email, tel_norm)
    created = contact is None
    if created:
        c = Contact(nome=body.nome.strip(), cognome=body.cognome.strip(), email=email, telefono=telefono, telefono_norm=tel_norm,
                    tipo="lead", fonte="manuale", sede=ev.get("sede", ""), data_acquisizione=datetime.now(ROME).date().isoformat(),
                    modifiche=[{"at": now_iso(), "campo": "creazione", "da": "", "a": "", "fonte": f"Ospite fuori lista · {ev['nome']}"}])
        contact = {**c.to_mongo(), "_id": (await db.contacts.insert_one(c.to_mongo())).inserted_id}
    contact_id = str(contact["_id"])
    if await db.invitations.find_one({"event_id": body.event_id, "contact_id": contact_id}):
        raise HTTPException(status_code=409, detail="Ospite già presente nella lista invitati: usa la ricerca per nome")
    now = now_iso()
    notes = [{"testo": body.nota.strip()[:1000], "at": now, "operatore": user["name"] or user["email"]}] if body.nota.strip() else []
    for _ in range(5):
        inv = Invitation(event_id=body.event_id, contact_id=contact_id, token=new_token(), alt_code=new_alt_code(), stato="entrato",
                         accompagnatori=body.accompagnatori, fuori_lista=True, entrato_at=now, checkin_operatore=user["name"] or user["email"],
                         checkin_operatore_id=user["id"], checkin_user_agent=request.headers.get("user-agent", "")[:300],
                         checkin_metodo="fuori_lista", checkin_punto_accesso=punto, note_checkin=notes,
                         accessi=[access_entry(punto, user, "primo_accesso", fuori_lista=True, at=now)])
        try:
            inv.id = str((await db.invitations.insert_one(inv.to_mongo())).inserted_id)
            break
        except DuplicateKeyError as e:
            if "event_contact" in str(e):
                raise HTTPException(status_code=409, detail="Ospite già presente nella lista invitati: usa la ricerca per nome")
    log = CheckinLog(event_id=body.event_id, invitation_id=inv.id, contact_id=contact_id, esito="valido", valore="fuori lista",
                     metodo="fuori_lista", operatore=user["name"] or user["email"], operatore_id=user["id"],
                     user_agent=inv.checkin_user_agent or "", punto_accesso=punto)
    await db.checkin_logs.insert_one(log.to_mongo())
    return {"esito": "valido", "messaggio": MESSAGES["valido"], "ospite": f"{contact.get('nome', '')} {contact.get('cognome', '')}".strip(),
            "accompagnatori": inv.accompagnatori, "fuori_lista": True, "contatto_creato": created, "contact_id": contact_id,
            "invitation_id": inv.id, "punto_accesso": punto, "entrato_at": now, "stats": await checkin_stats(body.event_id)}
