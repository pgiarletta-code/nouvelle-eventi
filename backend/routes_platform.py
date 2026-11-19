from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from core import now_iso, oid, raw_db, require_superadmin, set_tenant
from routes_users import EMAIL_RX, UserIn, UserPatch, add_member, list_members, patch_member
from settings_service import EDITABLE, HEX_RX, get_settings, logo_rel, update_settings
from tenancy import DEFAULT_SLUG, RESERVED, SLUG_RX

router = APIRouter(prefix="/platform", tags=["piattaforma"], dependencies=[Depends(require_superadmin)])
ATTIVI = ("in_preparazione", "inviti_programmati", "inviti_inviati", "evento_aperto")


class TenantIn(BaseModel):
    nome: str = ""
    slug: str = ""
    custom_host: Optional[str] = None
    sender_name: Optional[str] = None
    reply_to: Optional[str] = None
    colore_primario: Optional[str] = None
    colore_accento: Optional[str] = None
    privacy_text: Optional[str] = None
    atelier_indirizzi: Optional[str] = None
    atelier_telefono: Optional[str] = None
    atelier_email: Optional[str] = None
    atelier_orari: Optional[str] = None


def _fail(fields: dict):
    raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": fields})


async def _tenant(tid: str) -> dict:
    t = await raw_db.tenants.find_one({"_id": oid(tid)})
    if not t:
        raise HTTPException(status_code=404, detail="Cliente non trovato")
    return t


async def _counters(tid: str) -> dict:
    since = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
    sent = await raw_db.invitations.aggregate([
        {"$match": {"tenant_id": tid}}, {"$unwind": "$invii"},
        {"$match": {"invii.canale": "email", "invii.esito": "inviato", "invii.at": {"$gte": since}}}, {"$count": "n"}]).to_list(1)
    return {"eventi": await raw_db.events.count_documents({"tenant_id": tid}),
            "eventi_attivi": await raw_db.events.count_documents({"tenant_id": tid, "stato": {"$in": list(ATTIVI)}}),
            "contatti": await raw_db.contacts.count_documents({"tenant_id": tid}),
            "inviti": await raw_db.invitations.count_documents({"tenant_id": tid}),
            "email_30gg": sent[0]["n"] if sent else 0,
            "ingressi": await raw_db.checkin_logs.count_documents({"tenant_id": tid, "esito": "valido"}),
            "utenti": await raw_db.memberships.count_documents({"tenant_id": tid})}


async def _out(t: dict, counters: bool = True) -> dict:
    set_tenant(t)
    s = await get_settings()
    set_tenant(None)
    out = {"id": str(t["_id"]), "nome": t["nome"], "slug": t["slug"], "stato": t.get("stato", "attivo"), "custom_host": t.get("custom_host"),
           "created_at": t.get("created_at"), "logo_url": logo_rel(s), **{k: s.get(k, "") for k in EDITABLE if k != "logo_static"}}
    if counters:
        out["contatori"] = await _counters(str(t["_id"]))
    return out


async def _validate(body: TenantIn, current_id: Optional[str] = None) -> dict:
    errors, slug = {}, body.slug.strip().lower()
    if not body.nome.strip():
        errors["nome"] = "Il nome è obbligatorio"
    if not SLUG_RX.match(slug) or slug in RESERVED or len(slug) > 40:
        errors["slug"] = "Slug non valido: solo lettere minuscole, numeri e trattini"
    elif (other := await raw_db.tenants.find_one({"slug": slug})) and str(other["_id"]) != current_id:
        errors["slug"] = "Slug già in uso"
    for k in ("colore_primario", "colore_accento"):
        v = getattr(body, k)
        if v and not HEX_RX.match(v):
            errors[k] = "Colore non valido (formato #RRGGBB)"
    if body.reply_to and not EMAIL_RX.match(body.reply_to.strip()):
        errors["reply_to"] = "Email non valida"
    host = (body.custom_host or "").strip().lower().removeprefix("https://").removeprefix("http://").strip("/") or None
    if host and (other := await raw_db.tenants.find_one({"custom_host": host})) and str(other["_id"]) != current_id:
        errors["custom_host"] = "Dominio già associato a un altro cliente"
    if errors:
        _fail(errors)
    return {"nome": body.nome.strip(), "slug": slug, "custom_host": host}


async def _save_settings(t: dict, body: TenantIn):
    data = {k: v for k, v in body.model_dump().items() if k in EDITABLE and v is not None}
    if not (data.get("sender_name") or "").strip():
        data["sender_name"] = t["nome"]
    set_tenant(t)
    try:
        await update_settings(data)
    finally:
        set_tenant(None)


@router.get("/tenants")
async def list_tenants(archiviati: bool = False):
    flt = {} if archiviati else {"stato": {"$ne": "archiviato"}}
    return [await _out(t) for t in await raw_db.tenants.find(flt).sort("nome", 1).to_list(500)]


@router.post("/tenants/{tid}/archivia")
async def archive(tid: str):
    t = await _tenant(tid)
    if t["slug"] == DEFAULT_SLUG:
        raise HTTPException(status_code=422, detail="Il cliente principale non può essere archiviato")
    if t.get("stato") != "archiviato":
        await raw_db.tenants.update_one({"_id": t["_id"]}, {"$set": {"stato": "archiviato", "stato_precedente": t.get("stato", "attivo"), "archiviato_at": now_iso()}})
    return await _out({**t, "stato": "archiviato"})


@router.post("/tenants/{tid}/ripristina")
async def restore(tid: str):
    t = await _tenant(tid)
    stato = t.get("stato_precedente") or "attivo" if t.get("stato") == "archiviato" else t.get("stato", "attivo")
    await raw_db.tenants.update_one({"_id": t["_id"]}, {"$set": {"stato": stato}, "$unset": {"archiviato_at": ""}})
    return await _out({**t, "stato": stato})


@router.post("/tenants")
async def create_tenant(body: TenantIn):
    base = await _validate(body)
    t = {**base, "stato": "attivo", "created_at": now_iso()}
    t["_id"] = (await raw_db.tenants.insert_one(t)).inserted_id
    await _save_settings(t, body)
    return await _out(t)


@router.get("/tenants/{tid}")
async def get_tenant(tid: str):
    return await _out(await _tenant(tid))


@router.put("/tenants/{tid}")
async def update_tenant(tid: str, body: TenantIn):
    t = await _tenant(tid)
    base = await _validate(body, tid)
    await raw_db.tenants.update_one({"_id": t["_id"]}, {"$set": base})
    t.update(base)
    await _save_settings(t, body)
    return await _out(t)


@router.post("/tenants/{tid}/logo")
async def upload_logo(tid: str, file: UploadFile = File(...)):
    from routes_settings import upload_logo as settings_upload
    t = await _tenant(tid)
    set_tenant(t)
    try:
        return await settings_upload(file)
    finally:
        set_tenant(None)


@router.post("/tenants/{tid}/sospendi")
async def suspend(tid: str):
    t = await _tenant(tid)
    await raw_db.tenants.update_one({"_id": t["_id"]}, {"$set": {"stato": "sospeso", "sospeso_at": now_iso()}})
    return await _out({**t, "stato": "sospeso"})


@router.post("/tenants/{tid}/riattiva")
async def reactivate(tid: str):
    t = await _tenant(tid)
    await raw_db.tenants.update_one({"_id": t["_id"]}, {"$set": {"stato": "attivo"}})
    return await _out({**t, "stato": "attivo"})


@router.get("/tenants/{tid}/members")
async def members(tid: str):
    await _tenant(tid)
    return await list_members(tid)


@router.post("/tenants/{tid}/members")
async def add(tid: str, body: UserIn):
    await _tenant(tid)
    return await add_member(tid, body, allow_existing=True)


@router.patch("/tenants/{tid}/members/{user_id}")
async def patch(tid: str, user_id: str, body: UserPatch):
    await _tenant(tid)
    return await patch_member(tid, user_id, body, platform=True)


@router.get("/tenants/{tid}/audit")
async def audit(tid: str):
    await _tenant(tid)
    docs = await raw_db.audit_log.find({"tenant_id": tid}).sort("at", -1).to_list(200)
    return [{"id": str(d["_id"]), "user_name": d.get("user_name"), "method": d["method"], "path": d["path"], "at": d["at"]} for d in docs]


@router.get("/migration")
async def migration_log():
    docs = await raw_db.meta.find({"type": "migration_v5"}).sort("at", -1).to_list(20)
    return [{k: v for k, v in d.items() if k != "_id"} for d in docs]
