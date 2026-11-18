import os
import re
import secrets
from datetime import datetime, timezone, timedelta
from typing import Annotated, Optional
from zoneinfo import ZoneInfo

import bcrypt
import jwt
from bson import ObjectId
from fastapi import Depends, HTTPException, Request
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import AliasChoices, BaseModel, BeforeValidator, ConfigDict, Field

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]
ROME = ZoneInfo("Europe/Rome")
PUBLIC_APP_URL = os.environ["PUBLIC_APP_URL"].rstrip("/")
JWT_ALGORITHM = "HS256"

EVENT_STATI = {
    "in_preparazione": "In preparazione",
    "inviti_programmati": "Inviti programmati",
    "evento_aperto": "Evento aperto",
    "evento_concluso": "Evento concluso",
    "evento_annullato": "Evento annullato",
    "evento_archiviato": "Evento archiviato",
}
TIPOLOGIE = {
    "sfilata": ("Sfilata", "SFI"),
    "presentazione_collezione": ("Presentazione collezione", "PRE"),
    "open_day": ("Open day", "OPD"),
    "trunk_show": ("Trunk show", "TRK"),
    "incontro_riservato": ("Incontro riservato", "INC"),
    "iniziativa_promozionale": ("Iniziativa promozionale", "PRO"),
    "altro": ("Altro", "EVT"),
}
FONTI = {"meta": "Meta", "google_form": "Google Form", "sito": "Sito", "landing_page": "Landing page", "manuale": "Manuale", "import": "Import"}
INVITO_STATI = ["da_inviare", "inviato", "errore", "confermato", "annullato", "entrato"]

PyObjectId = Annotated[str, BeforeValidator(lambda v: str(v) if isinstance(v, ObjectId) else v)]


class BaseDocument(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="ignore")
    id: Optional[PyObjectId] = Field(default=None, validation_alias=AliasChoices("_id", "id"), serialization_alias="id")

    @classmethod
    def from_mongo(cls, doc):
        return cls.model_validate(doc) if doc else None

    def to_mongo(self) -> dict:
        data = self.model_dump(exclude={"id"})
        if self.id:
            data["_id"] = ObjectId(self.id)
        return data

    def out(self) -> dict:
        return self.model_dump(by_alias=True)


def oid(value: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise HTTPException(status_code=404, detail="Elemento non trovato")
    return ObjectId(value)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_rome(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=ROME)
    return dt.astimezone(timezone.utc).isoformat()


def fmt_rome(iso: Optional[str], with_time: bool = True) -> str:
    if not iso:
        return ""
    dt = datetime.fromisoformat(iso).astimezone(ROME)
    return dt.strftime("%d/%m/%Y %H:%M" if with_time else "%d/%m/%Y")


def normalize_phone(phone: Optional[str]) -> Optional[str]:
    if not phone or not str(phone).strip():
        return None
    raw = str(phone).strip()
    digits = re.sub(r"\D", "", raw)
    if not digits:
        return None
    if raw.startswith("00"):
        digits = digits[2:]
    elif not raw.startswith("+") and len(digits) <= 10 and digits[0] in "03":
        digits = "39" + digits
    return digits


ALT_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_alt_code() -> str:
    return "".join(secrets.choice(ALT_ALPHABET) for _ in range(7))


def new_token() -> str:
    return secrets.token_urlsafe(24)


def invite_link(token: str) -> str:
    return f"{PUBLIC_APP_URL}/invito/{token}"


# --- Auth ---
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: str, email: str, role: str) -> str:
    payload = {"sub": user_id, "email": email, "role": role, "type": "access",
               "exp": datetime.now(timezone.utc) + timedelta(hours=12)}
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=JWT_ALGORITHM)


async def get_current_user(request: Request) -> dict:
    token = request.cookies.get("access_token")
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Non autenticato")
    try:
        payload = jwt.decode(token, os.environ["JWT_SECRET"], algorithms=[JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Sessione scaduta")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token non valido")
    if payload.get("type") != "access" or not ObjectId.is_valid(payload.get("sub", "")):
        raise HTTPException(status_code=401, detail="Token non valido")
    user = await db.users.find_one({"_id": ObjectId(payload["sub"])})
    if not user:
        raise HTTPException(status_code=401, detail="Utente non trovato")
    if user.get("attivo") is False:
        raise HTTPException(status_code=401, detail="Utente disattivato")
    return user_public(user)


def user_public(user: dict) -> dict:
    return {"id": str(user["_id"]), "email": user["email"], "name": user.get("name", ""), "role": user["role"],
            "puo_fuori_lista": user["role"] == "admin" or bool(user.get("puo_fuori_lista")), "attivo": user.get("attivo", True) is not False,
            "created_at": user.get("created_at")}


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Accesso riservato agli amministratori")
    return user


async def require_staff(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] not in ("admin", "operatore"):
        raise HTTPException(status_code=403, detail="Accesso non autorizzato")
    return user
