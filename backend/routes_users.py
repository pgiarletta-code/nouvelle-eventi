import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import hash_password, now_iso, oid, raw_db, require_admin, user_public

router = APIRouter(prefix="/users", tags=["utenti"], dependencies=[Depends(require_admin)])
EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class UserIn(BaseModel):
    name: str = ""
    email: str = ""
    password: str = ""
    role: str = "operatore"
    puo_fuori_lista: bool = False


class UserPatch(BaseModel):
    name: Optional[str] = None
    password: Optional[str] = None
    role: Optional[str] = None
    puo_fuori_lista: Optional[bool] = None
    attivo: Optional[bool] = None


class DigestIn(BaseModel):
    digest_attivo: bool = True
    digest_email: str = ""


def _fail(fields: dict):
    raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": fields})


async def list_members(tid: str) -> list[dict]:
    out = []
    for m in await raw_db.memberships.find({"tenant_id": tid}).to_list(1000):
        u = await raw_db.users.find_one({"_id": oid(m["user_id"])})
        if u:
            out.append(user_public(u, m))
    return sorted(out, key=lambda u: (u["role"], u["name"].lower()))


async def add_member(tid: str, body: UserIn, allow_existing: bool = False) -> dict:
    email = body.email.strip().lower()
    errors = {}
    if not EMAIL_RX.match(email):
        errors["email"] = "Email non valida"
    if body.role not in ("operatore", "admin"):
        errors["role"] = "Ruolo non valido"
    user = await raw_db.users.find_one({"email": email}) if not errors else None
    if not user:
        if not body.name.strip():
            errors["name"] = "Il nome è obbligatorio"
        if len(body.password) < 8:
            errors["password"] = "La password deve avere almeno 8 caratteri"
    elif user.get("is_superadmin"):
        errors["email"] = "Utente Studio Nouvelle: accesso già garantito"
    elif not allow_existing:
        errors["email"] = "Email già registrata: per associare un utente esistente contatta Studio Nouvelle"
    if errors:
        _fail(errors)
    if not user:
        user = {"email": email, "password_hash": hash_password(body.password), "name": body.name.strip(), "attivo": True, "created_at": now_iso()}
        user["_id"] = (await raw_db.users.insert_one(user)).inserted_id
    uid = str(user["_id"])
    if await raw_db.memberships.find_one({"user_id": uid, "tenant_id": tid}):
        _fail({"email": "Utente già associato a questo cliente"})
    m = {"user_id": uid, "tenant_id": tid, "role": body.role, "puo_fuori_lista": body.puo_fuori_lista, "attivo": True,
         "digest_attivo": body.role == "admin", "created_at": now_iso()}
    await raw_db.memberships.insert_one(m)
    return user_public(user, m)


async def patch_member(tid: str, user_id: str, body: UserPatch, me_id: Optional[str] = None, platform: bool = False) -> dict:
    m = await raw_db.memberships.find_one({"user_id": user_id, "tenant_id": tid})
    if not m:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    uupd, mupd = {}, {}
    shared = await raw_db.memberships.count_documents({"user_id": user_id, "tenant_id": {"$ne": tid}}) > 0
    if shared and not platform and (body.name is not None or body.password):
        raise HTTPException(status_code=403, detail="Utente associato anche ad altri clienti: nome e password sono gestiti da Studio Nouvelle")
    if body.name is not None:
        if not body.name.strip():
            _fail({"name": "Il nome è obbligatorio"})
        uupd["name"] = body.name.strip()
    if body.password:
        if len(body.password) < 8:
            _fail({"password": "La password deve avere almeno 8 caratteri"})
        uupd["password_hash"] = hash_password(body.password)
    if body.role is not None:
        if body.role not in ("operatore", "admin"):
            _fail({"role": "Ruolo non valido"})
        mupd["role"] = body.role
    if body.puo_fuori_lista is not None:
        mupd["puo_fuori_lista"] = body.puo_fuori_lista
    if body.attivo is not None:
        if user_id == me_id and not body.attivo:
            raise HTTPException(status_code=422, detail="Non puoi disattivare il tuo utente")
        mupd["attivo"] = body.attivo
    if uupd:
        await raw_db.users.update_one({"_id": oid(user_id)}, {"$set": uupd})
    if mupd:
        await raw_db.memberships.update_one({"_id": m["_id"]}, {"$set": mupd})
    return user_public(await raw_db.users.find_one({"_id": oid(user_id)}), {**m, **mupd})


async def _my_membership(me: dict) -> dict:
    return await raw_db.memberships.find_one({"user_id": me["id"], "tenant_id": me["tenant"]["id"]}) or {}


@router.get("/me/digest")
async def get_digest(me: dict = Depends(require_admin)):
    m = await _my_membership(me)
    return {"digest_attivo": m.get("digest_attivo") is not False, "digest_email": m.get("digest_email") or me["email"]}


@router.put("/me/digest")
async def put_digest(body: DigestIn, me: dict = Depends(require_admin)):
    email = body.digest_email.strip().lower()
    if email and not EMAIL_RX.match(email):
        _fail({"digest_email": "Email non valida"})
    if me["impersonating"]:
        raise HTTPException(status_code=422, detail="Riepilogo non disponibile in modalità Studio Nouvelle")
    await raw_db.memberships.update_one({"user_id": me["id"], "tenant_id": me["tenant"]["id"]},
                                        {"$set": {"digest_attivo": body.digest_attivo, "digest_email": email or None}})
    return {"digest_attivo": body.digest_attivo, "digest_email": email or me["email"]}


@router.get("")
async def list_users(me: dict = Depends(require_admin)):
    return await list_members(me["tenant"]["id"])


@router.post("")
async def create_user(body: UserIn, me: dict = Depends(require_admin)):
    return await add_member(me["tenant"]["id"], body)


@router.patch("/{user_id}")
async def update_user(user_id: str, body: UserPatch, me: dict = Depends(require_admin)):
    return await patch_member(me["tenant"]["id"], user_id, body, me["id"])
