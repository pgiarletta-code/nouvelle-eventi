import ipaddress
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

from tenancy import TenantDB, current_tenant, set_tenant, tenant_slug  # noqa: E402,F401

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
raw_db = client[os.environ["DB_NAME"]]
db = TenantDB(raw_db)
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


def public_base() -> str:
    slug = tenant_slug()
    return f"{PUBLIC_APP_URL}/{slug}" if slug else PUBLIC_APP_URL


def invite_link(token: str) -> str:
    return f"{public_base()}/invito/{token}"


# --- Auth ---
def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain: str, hashed: str) -> bool:
    return bcrypt.checkpw(plain.encode(), hashed.encode())


def create_access_token(user_id: str, email: str, tenant_id: Optional[str] = None) -> str:
    payload = {"sub": user_id, "email": email, "tid": tenant_id, "type": "access",
               "exp": datetime.now(timezone.utc) + timedelta(hours=12)}
    return jwt.encode(payload, os.environ["JWT_SECRET"], algorithm=JWT_ALGORITHM)


async def active_memberships(user: dict) -> list[dict]:
    out = []
    for m in await raw_db.memberships.find({"user_id": str(user["_id"]), "attivo": {"$ne": False}}).to_list(100):
        t = await raw_db.tenants.find_one({"_id": ObjectId(m["tenant_id"])})
        if t:
            out.append({**m, "tenant": t})
    return out


def tenant_public(t: dict) -> dict:
    return {"id": str(t["_id"]), "nome": t["nome"], "slug": t["slug"], "stato": t.get("stato", "attivo")}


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
    user = await raw_db.users.find_one({"_id": ObjectId(payload["sub"])})
    if not user:
        raise HTTPException(status_code=401, detail="Utente non trovato")
    if user.get("attivo") is False:
        raise HTTPException(status_code=401, detail="Utente disattivato")
    out = {"id": str(user["_id"]), "email": user["email"], "name": user.get("name", ""), "is_superadmin": bool(user.get("is_superadmin")),
           "role": "superadmin" if user.get("is_superadmin") else "none", "puo_fuori_lista": False, "tenant": None, "impersonating": False,
           "attivo": True}
    tid = payload.get("tid")
    if tid and ObjectId.is_valid(tid):
        tenant = await raw_db.tenants.find_one({"_id": ObjectId(tid)})
        if not tenant:
            raise HTTPException(status_code=401, detail="Cliente non trovato")
        if out["is_superadmin"]:
            out.update(role="admin", puo_fuori_lista=True, impersonating=True)
        else:
            if tenant.get("stato", "attivo") != "attivo":
                raise HTTPException(status_code=403, detail="Cliente archiviato" if tenant["stato"] == "archiviato" else "Cliente sospeso")
            m = await raw_db.memberships.find_one({"user_id": out["id"], "tenant_id": tid})
            if not m:
                raise HTTPException(status_code=403, detail="Nessun cliente associato al tuo account")
            if m.get("attivo") is False:
                raise HTTPException(status_code=401, detail="Utente disattivato")
            out.update(role=m["role"], puo_fuori_lista=m["role"] == "admin" or bool(m.get("puo_fuori_lista")))
        out["tenant"] = tenant_public(tenant)
        set_tenant(tenant)
        if out["impersonating"] and request.method in ("POST", "PUT", "PATCH", "DELETE"):
            await raw_db.audit_log.insert_one({"tenant_id": tid, "user_id": out["id"], "user_name": out["name"] or out["email"],
                                               "method": request.method, "path": request.url.path, "at": now_iso()})
    return out


def user_public(user: dict, m: Optional[dict] = None) -> dict:
    role = (m or {}).get("role") or user.get("role")
    return {"id": str(user["_id"]), "email": user["email"], "name": user.get("name", ""), "role": role,
            "puo_fuori_lista": role == "admin" or bool((m or user).get("puo_fuori_lista")),
            "attivo": (m or user).get("attivo", True) is not False, "created_at": user.get("created_at")}


async def require_superadmin(user: dict = Depends(get_current_user)) -> dict:
    if not user["is_superadmin"]:
        raise HTTPException(status_code=403, detail="Accesso riservato a Studio Nouvelle")
    return user


async def require_admin(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Accesso riservato agli amministratori")
    return user


async def require_staff(user: dict = Depends(get_current_user)) -> dict:
    if user["role"] not in ("admin", "operatore"):
        raise HTTPException(status_code=403, detail="Accesso non autorizzato")
    return user


async def public_ctx(request: Request):
    from tenancy import resolve_public_tenant
    return await resolve_public_tenant(request, raw_db)


async def for_each_tenant(fn, *args):
    """Run a job once per active tenant with that tenant's context (branding/settings/data)."""
    results = []
    for t in await raw_db.tenants.find({"stato": {"$nin": ["sospeso", "archiviato"]}}).to_list(1000):
        set_tenant(t)
        try:
            results.append(await fn(*args))
        finally:
            set_tenant(None)
    return results


_TRUSTED_PROXY_NETS = [ipaddress.ip_network(n) for n in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8", "100.64.0.0/10", "::1/128", "fc00::/7",
    "35.191.0.0/16", "130.211.0.0/22", "35.244.0.0/14", "34.96.0.0/12", "34.128.0.0/10",
    "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18", "108.162.192.0/18",
    "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17", "162.158.0.0/15", "104.16.0.0/13",
    "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22", "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32",
    "2405:b500::/32", "2405:8100::/32", "2a06:98c0::/29", "2c0f:f248::/32")]


def _trusted_proxy(ip: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    return any(addr in n for n in _TRUSTED_PROXY_NETS)


def client_ip(request: Request) -> str:
    """Real visitor IP: CDN header if present, else rightmost X-Forwarded-For hop that is not a known proxy/LB."""
    for h in ("cf-connecting-ip", "true-client-ip", "x-real-ip"):
        if request.headers.get(h):
            return request.headers[h].strip()
    hops = [x.strip() for x in request.headers.get("x-forwarded-for", "").split(",") if x.strip()]
    for ip in reversed(hops):
        if not _trusted_proxy(ip):
            return ip
    if hops:
        return hops[0]
    return request.client.host if request.client else "sconosciuto"



def clean_env(name: str) -> str:
    """Env value with surrounding whitespace, newlines and quotes removed (secret panels sometimes add them)."""
    v = (os.environ.get(name) or "").strip()
    while len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        v = v[1:-1].strip()
    return v
