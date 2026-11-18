import re
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from pymongo.errors import DuplicateKeyError

from core import db, hash_password, now_iso, oid, require_admin, user_public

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
    puo_fuori_lista: Optional[bool] = None
    attivo: Optional[bool] = None


def _fail(fields: dict):
    raise HTTPException(status_code=422, detail={"message": "Correggi i campi evidenziati", "fields": fields})


@router.get("")
async def list_users():
    docs = await db.users.find({}).sort([("role", 1), ("name", 1)]).to_list(500)
    return [user_public(d) for d in docs]


@router.post("")
async def create_user(body: UserIn):
    email = body.email.strip().lower()
    errors = {}
    if not body.name.strip():
        errors["name"] = "Il nome è obbligatorio"
    if not EMAIL_RX.match(email):
        errors["email"] = "Email non valida"
    if len(body.password) < 8:
        errors["password"] = "La password deve avere almeno 8 caratteri"
    if body.role not in ("operatore", "admin"):
        errors["role"] = "Ruolo non valido"
    if errors:
        _fail(errors)
    doc = {"email": email, "password_hash": hash_password(body.password), "name": body.name.strip(), "role": body.role,
           "puo_fuori_lista": body.puo_fuori_lista, "attivo": True, "created_at": now_iso()}
    try:
        res = await db.users.insert_one(doc)
    except DuplicateKeyError:
        _fail({"email": "Email già registrata"})
    doc["_id"] = res.inserted_id
    return user_public(doc)


@router.patch("/{user_id}")
async def update_user(user_id: str, body: UserPatch, me: dict = Depends(require_admin)):
    update = {}
    if body.name is not None:
        if not body.name.strip():
            _fail({"name": "Il nome è obbligatorio"})
        update["name"] = body.name.strip()
    if body.password:
        if len(body.password) < 8:
            _fail({"password": "La password deve avere almeno 8 caratteri"})
        update["password_hash"] = hash_password(body.password)
    if body.puo_fuori_lista is not None:
        update["puo_fuori_lista"] = body.puo_fuori_lista
    if body.attivo is not None:
        if user_id == me["id"] and not body.attivo:
            raise HTTPException(status_code=422, detail="Non puoi disattivare il tuo utente")
        update["attivo"] = body.attivo
    doc = await db.users.find_one_and_update({"_id": oid(user_id)}, {"$set": update}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    return user_public(doc)
