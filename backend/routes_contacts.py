import csv
import io
import re
from datetime import datetime
from typing import Optional

import openpyxl
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from core import EVENT_STATI, FONTI, db, normalize_phone, now_iso, oid, require_admin
from models import Contact, ContactIn, Event, Invitation
from templates import session_label, session_of
from tracking import tracking_summary
from routes_checkin import legacy_accessi
from routes_followups import followups_out

router = APIRouter(prefix="/contacts", tags=["contatti"], dependencies=[Depends(require_admin)])
FASCE = ("bassa", "media", "alta", "premium")


def _clean(body: ContactIn) -> dict:
    data = body.model_dump()
    data["email"] = (data.get("email") or "").strip().lower() or None
    data["telefono"] = (data.get("telefono") or "").strip() or None
    if not data["email"] and not data["telefono"]:
        raise HTTPException(status_code=422, detail="Inserisci almeno email o telefono")
    data["telefono_norm"] = normalize_phone(data["telefono"])
    data["tipo"] = data["tipo"] if data["tipo"] in ("cliente", "lead") else "lead"
    data["fonte"] = data["fonte"] if data["fonte"] in FONTI else "manuale"
    data["data_nozze"] = data.get("data_nozze") or None
    data["fascia_valore"] = data["fascia_valore"] if data["fascia_valore"] in FASCE else ""
    data["data_appuntamento"] = data.get("data_appuntamento") or None
    data["data_acquisizione"] = data.get("data_acquisizione") or None
    for k in ("provincia", "regione", "campagna_meta", "collezione_interesse", "sede"):
        data[k] = (data.get(k) or "").strip()
    data["provincia"] = data["provincia"].upper()
    return data


@router.get("")
async def list_contacts(q: str = "", tipo: str = "", sede: str = "", fonte: str = ""):
    query: dict = {}
    if q.strip():
        rx = {"$regex": re.escape(q.strip()), "$options": "i"}
        digits = re.sub(r"\D", "", q)
        ors = [{"nome": rx}, {"cognome": rx}, {"email": rx}, {"telefono": rx}]
        if len(digits) >= 3:
            ors.append({"telefono_norm": {"$regex": digits}})
        parts = q.strip().split()
        if len(parts) > 1:
            ors.append({"nome": {"$regex": re.escape(parts[0]), "$options": "i"},
                        "cognome": {"$regex": re.escape(" ".join(parts[1:])), "$options": "i"}})
        query["$or"] = ors
    for key, val in (("tipo", tipo), ("sede", sede), ("fonte", fonte)):
        if val:
            query[key] = val
    docs = await db.contacts.find(query).sort([("cognome", 1), ("nome", 1)]).to_list(2000)
    return [Contact.from_mongo(d).out() for d in docs]


@router.get("/meta")
async def contacts_meta():
    distinct = {}
    for k in ("sede", "provincia", "regione", "campagna_meta", "collezione_interesse"):
        distinct[k] = sorted([s for s in await db.contacts.distinct(k) if s])
    eventi = [{"id": str(e["_id"]), "nome": e["nome"], "codice": e["codice"]} for e in await db.events.find({}, {"nome": 1, "codice": 1}).sort("data_inizio", -1).to_list(500)]
    return {"sedi": distinct["sede"], "province": distinct["provincia"], "regioni": distinct["regione"],
            "campagne": distinct["campagna_meta"], "collezioni": distinct["collezione_interesse"], "fasce": list(FASCE),
            "fonti": FONTI, "eventi": eventi}


@router.post("")
async def create_contact(body: ContactIn):
    contact = Contact(**_clean(body))
    res = await db.contacts.insert_one(contact.to_mongo())
    contact.id = str(res.inserted_id)
    return contact.out()


@router.get("/{contact_id}")
async def get_contact(contact_id: str):
    doc = await db.contacts.find_one({"_id": oid(contact_id)})
    if not doc:
        raise HTTPException(status_code=404, detail="Contatto non trovato")
    return Contact.from_mongo(doc).out()


@router.put("/{contact_id}")
async def update_contact(contact_id: str, body: ContactIn):
    data = _clean(body)
    data["updated_at"] = now_iso()
    res = await db.contacts.find_one_and_update({"_id": oid(contact_id)}, {"$set": data}, return_document=True)
    if not res:
        raise HTTPException(status_code=404, detail="Contatto non trovato")
    return Contact.from_mongo(res).out()


@router.get("/{contact_id}/events")
async def contact_events(contact_id: str):
    invs = [Invitation.from_mongo(d) for d in await db.invitations.find({"contact_id": contact_id}).to_list(500)]
    events = {str(e["_id"]): Event.from_mongo(e) for e in
              await db.events.find({"_id": {"$in": [oid(i.event_id) for i in invs]}}).to_list(500)}
    followups = await followups_out(await db.followups.find({"contact_id": contact_id}).sort("created_at", -1).to_list(1000))
    out = []
    for inv in invs:
        ev = events.get(inv.event_id)
        if not ev:
            continue
        out.append({
            "invitation_id": inv.id, "event_id": ev.id, "evento": ev.nome, "codice": ev.codice,
            "data_evento": ev.data_inizio, "stato_evento": ev.stato, "stato_evento_label": EVENT_STATI.get(ev.stato),
            "data_invio": inv.data_invio, "canale": inv.canale, "stato_invio": inv.stato_invio,
            "errore_motivo": inv.errore_motivo, "stato": inv.stato, "accompagnatori": inv.accompagnatori,
            "entrato_at": inv.entrato_at, "checkin_operatore": inv.checkin_operatore,
            "tentativi_ripetuti": inv.tentativi_ripetuti, "note_operatore": inv.note_operatore,
            "mancata_partecipazione": ev.stato == "evento_concluso" and inv.stato != "entrato",
            "sessione": session_label(session_of(ev.to_mongo(), inv.out())) or None,
            "fuori_fascia": inv.checkin_fuori_fascia, "autorizzato_manualmente": inv.checkin_autorizzato_manualmente,
            "tracking_summary": tracking_summary(inv.out()), "promemoria_inviato_at": inv.promemoria_inviato_at,
            "fuori_lista": inv.fuori_lista, "bloccato": inv.bloccato, "uscito_at": inv.uscito_at,
            "punto_accesso": inv.checkin_punto_accesso, "accessi": legacy_accessi(inv.out()), "note_checkin": inv.note_checkin,
            "followups": [f for f in followups if f["event_id"] == ev.id],
        })
    out.sort(key=lambda r: r["data_evento"] or "", reverse=True)
    return out


# --- Import ---
HEADER_MAP = {
    "nome": "nome", "name": "nome", "firstname": "nome",
    "cognome": "cognome", "surname": "cognome", "lastname": "cognome",
    "email": "email", "e-mail": "email", "mail": "email",
    "telefono": "telefono", "phone": "telefono", "cellulare": "telefono", "tel": "telefono", "cell": "telefono",
    "tipo": "tipo", "fonte": "fonte", "sede": "sede",
    "datanozze": "data_nozze", "nozze": "data_nozze", "datamatrimonio": "data_nozze",
    "consensowhatsapp": "consenso_whatsapp", "whatsapp": "consenso_whatsapp",
    "consensonewsletter": "consenso_newsletter", "newsletter": "consenso_newsletter",
    "note": "note", "externalcrmid": "external_crm_id",
    "provincia": "provincia", "prov": "provincia", "regione": "regione",
    "campagnameta": "campagna_meta", "campagna": "campagna_meta",
    "collezionediinteresse": "collezione_interesse", "collezioneinteresse": "collezione_interesse", "collezione": "collezione_interesse",
    "appuntamentoeffettuato": "appuntamento_effettuato", "appuntamento": "appuntamento_effettuato",
    "dataappuntamento": "data_appuntamento", "fasciadivalore": "fascia_valore", "fasciavalore": "fascia_valore",
    "dataacquisizione": "data_acquisizione", "dataacquisizionelead": "data_acquisizione",
}
FONTE_ALIASES = {**{k: k for k in FONTI}, **{v.lower(): k for k, v in FONTI.items()}, "googleform": "google_form", "landing": "landing_page"}


def _norm_header(h) -> Optional[str]:
    key = re.sub(r"[\s_]", "", str(h or "").strip().lower())
    return HEADER_MAP.get(key)


def _bool(v) -> bool:
    return str(v or "").strip().lower() in ("si", "sì", "yes", "true", "1", "x", "y", "s", "vero")


def _date(v) -> Optional[str]:
    if v in (None, ""):
        return None
    if isinstance(v, datetime):
        return v.date().isoformat()
    s = str(v).strip()
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(s, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _rows_from_file(name: str, content: bytes) -> list[dict]:
    if name.endswith(".xlsx"):
        ws = openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return []
        headers = [_norm_header(h) for h in rows[0]]
        return [{h: v for h, v in zip(headers, r) if h} for r in rows[1:] if any(c not in (None, "") for c in r)]
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("latin-1")
    first = text.splitlines()[0] if text.strip() else ""
    delim = ";" if first.count(";") > first.count(",") else ","
    reader = csv.reader(io.StringIO(text), delimiter=delim)
    rows = list(reader)
    if not rows:
        return []
    headers = [_norm_header(h) for h in rows[0]]
    return [{h: v for h, v in zip(headers, r) if h} for r in rows[1:] if any(c.strip() for c in r)]


@router.post("/import")
async def import_contacts(file: UploadFile = File(...)):
    name = (file.filename or "").lower()
    if not (name.endswith(".csv") or name.endswith(".xlsx")):
        raise HTTPException(status_code=422, detail="Formato non supportato: carica un file .csv o .xlsx")
    try:
        rows = _rows_from_file(name, await file.read())
    except Exception:
        raise HTTPException(status_code=422, detail="Impossibile leggere il file")
    emails = set(e for e in await db.contacts.distinct("email") if e)
    phones = set(p for p in await db.contacts.distinct("telefono_norm") if p)
    imported, duplicates, invalid, to_insert = 0, 0, 0, []
    for row in rows:
        email = str(row.get("email") or "").strip().lower() or None
        telefono = str(row.get("telefono") or "").strip() or None
        tel_norm = normalize_phone(telefono)
        if not email and not tel_norm:
            invalid += 1
            continue
        if (email and email in emails) or (tel_norm and tel_norm in phones):
            duplicates += 1
            continue
        fonte = FONTE_ALIASES.get(re.sub(r"\s", "", str(row.get("fonte") or "").lower()), "import")
        tipo = str(row.get("tipo") or "").strip().lower()
        contact = Contact(
            nome=str(row.get("nome") or "").strip(), cognome=str(row.get("cognome") or "").strip(),
            email=email, telefono=telefono, telefono_norm=tel_norm,
            tipo="cliente" if tipo.startswith("client") else "lead", fonte=fonte,
            sede=str(row.get("sede") or "").strip(), data_nozze=_date(row.get("data_nozze")),
            consenso_whatsapp=_bool(row.get("consenso_whatsapp")), consenso_newsletter=_bool(row.get("consenso_newsletter")),
            note=str(row.get("note") or "").strip(), external_crm_id=str(row.get("external_crm_id") or "").strip() or None,
            provincia=str(row.get("provincia") or "").strip().upper(), regione=str(row.get("regione") or "").strip(),
            campagna_meta=str(row.get("campagna_meta") or "").strip(), collezione_interesse=str(row.get("collezione_interesse") or "").strip(),
            appuntamento_effettuato=_bool(row.get("appuntamento_effettuato")), data_appuntamento=_date(row.get("data_appuntamento")),
            fascia_valore=(lambda f: f if f in FASCE else "")(str(row.get("fascia_valore") or "").strip().lower()),
            data_acquisizione=_date(row.get("data_acquisizione")) or datetime.now().date().isoformat(),
        )
        to_insert.append(contact.to_mongo())
        if email:
            emails.add(email)
        if tel_norm:
            phones.add(tel_norm)
        imported += 1
    if to_insert:
        await db.contacts.insert_many(to_insert)
    msg = f"Importati {imported} contatti, {duplicates} duplicati saltati"
    return {"importati": imported, "duplicati": duplicates, "non_validi": invalid, "message": msg}
