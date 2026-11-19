import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from pydantic import BaseModel

from core import PUBLIC_APP_URL, client_ip, get_current_user, hash_password, now_iso, oid, raw_db, require_superadmin, verify_password
from emailer import send_email

router = APIRouter(tags=["password"])
EMAIL_RX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RESET_TTL, INVITE_TTL = timedelta(minutes=60), timedelta(hours=72)
RATE_WINDOW, RATE_MAX = timedelta(minutes=15), 3
NEUTRAL = "Se l'email esiste riceverai un link per reimpostare la password"
JOST = "Jost,Futura,Century Gothic,Arial,sans-serif"


class ForgotIn(BaseModel):
    email: str = ""


class ResetIn(BaseModel):
    token: str = ""
    password: str = ""


class ChangeIn(BaseModel):
    current_password: str = ""
    new_password: str = ""


class SuperIn(BaseModel):
    email: str = ""
    name: str = ""


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _check_password(pwd: str, field: str = "password"):
    if len(pwd) < 8:
        raise HTTPException(status_code=422, detail={"message": "La password deve avere almeno 8 caratteri", "fields": {field: "La password deve avere almeno 8 caratteri"}})


async def _issue_token(user: dict, kind: str, ttl: timedelta) -> str:
    token = secrets.token_urlsafe(32)
    await raw_db.password_reset_tokens.update_many({"user_id": str(user["_id"]), "used": False}, {"$set": {"used": True, "superseded": True}})
    await raw_db.password_reset_tokens.insert_one({"token_hash": _hash(token), "user_id": str(user["_id"]), "kind": kind, "used": False,
                                                   "created_at": now_iso(), "expires_at": datetime.now(timezone.utc) + ttl})
    return token


def _mail(title: str, intro: str, link: str, cta: str, note: str) -> str:
    return (f'<div style="font-family:{JOST};color:#1B2A5E;max-width:520px;margin:0 auto;padding:32px">'
            f'<p style="font-size:12px;letter-spacing:3px;text-transform:uppercase;color:#12B886;font-weight:600">Nouvelle Eventi</p>'
            f'<h1 style="font-size:24px;font-weight:600;margin:8px 0 16px">{title}</h1><p style="font-size:15px;line-height:1.6;color:#374151">{intro}</p>'
            f'<p style="margin:28px 0"><a href="{link}" style="background:#1B2A5E;color:#fff;text-decoration:none;padding:14px 26px;border-radius:999px;font-weight:600;font-size:15px">{cta}</a></p>'
            f'<p style="font-size:13px;color:#6B7280;line-height:1.6">{note}<br>Se il pulsante non funziona copia questo link: {link}</p></div>')


async def _send_reset(user: dict, token: str):
    link = f"{PUBLIC_APP_URL}/reset-password/{token}"
    try:
        await send_email(to=user["email"], subject="Reimposta la tua password – Nouvelle Eventi", from_name="Nouvelle Eventi",
                         html=_mail("Reimposta la password", f"Ciao {user.get('name') or ''}, abbiamo ricevuto una richiesta di reimpostazione della password.",
                                    link, "Reimposta password", "Il link è valido 60 minuti e può essere usato una sola volta. Se non hai fatto tu la richiesta, ignora questa email."))
    except Exception:
        pass


async def _send_invite(user: dict, token: str, by: str):
    link = f"{PUBLIC_APP_URL}/reset-password/{token}"
    await send_email(to=user["email"], subject="Accesso super-amministratore – Nouvelle Eventi", from_name="Nouvelle Eventi",
                     html=_mail("Benvenuto in Nouvelle Eventi", f"{by} ti ha aggiunto come super-amministratore della piattaforma. Imposta la tua password per accedere.",
                                link, "Imposta la password", "Il link è valido 72 ore e può essere usato una sola volta."))


@router.post("/auth/forgot-password")
async def forgot_password(body: ForgotIn, request: Request, bg: BackgroundTasks):
    email = body.email.strip().lower()
    if not EMAIL_RX.match(email):
        raise HTTPException(status_code=422, detail={"message": "Email non valida", "fields": {"email": "Email non valida"}})
    key = f"{email}|{client_ip(request)}"
    since = (datetime.now(timezone.utc) - RATE_WINDOW).isoformat()
    if await raw_db.rate_limits.count_documents({"ip": key, "scope": "reset", "at": {"$gt": since}}) >= RATE_MAX:
        raise HTTPException(status_code=429, detail="Troppi tentativi, riprova più tardi")
    await raw_db.rate_limits.insert_one({"ip": key, "scope": "reset", "at": now_iso(), "expire_at": datetime.now(timezone.utc) + RATE_WINDOW})
    user = await raw_db.users.find_one({"email": email})
    if user and user.get("attivo") is not False:
        bg.add_task(_send_reset, user, await _issue_token(user, "reset", RESET_TTL))
    return {"ok": True, "message": NEUTRAL}


async def _valid_token(token: str) -> dict:
    doc = await raw_db.password_reset_tokens.find_one({"token_hash": _hash(token)})
    exp = doc and doc["expires_at"]
    if exp and exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if not doc or doc.get("used") or exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Link non valido o scaduto")
    return doc


@router.get("/auth/reset-password/{token}")
async def check_reset(token: str):
    doc = await _valid_token(token)
    user = await raw_db.users.find_one({"_id": oid(doc["user_id"])})
    return {"ok": True, "kind": doc.get("kind", "reset"), "email": user["email"] if user else ""}


@router.post("/auth/reset-password")
async def reset_password(body: ResetIn):
    _check_password(body.password)
    doc = await _valid_token(body.token)
    res = await raw_db.password_reset_tokens.update_one({"_id": doc["_id"], "used": False}, {"$set": {"used": True, "used_at": now_iso()}})
    if not res.modified_count:
        raise HTTPException(status_code=400, detail="Link non valido o scaduto")
    user = await raw_db.users.find_one_and_update({"_id": oid(doc["user_id"])}, {"$set": {"password_hash": hash_password(body.password), "password_updated_at": now_iso()}})
    if user:
        await raw_db.login_attempts.delete_one({"identifier": user["email"]})
    return {"ok": True, "message": "Password aggiornata: ora puoi accedere"}


@router.post("/auth/change-password")
async def change_password(body: ChangeIn, user: dict = Depends(get_current_user)):
    doc = await raw_db.users.find_one({"_id": oid(user["id"])})
    if not verify_password(body.current_password, doc["password_hash"]):
        raise HTTPException(status_code=422, detail={"message": "Password attuale non corretta", "fields": {"current_password": "Password attuale non corretta"}})
    _check_password(body.new_password, "new_password")
    await raw_db.users.update_one({"_id": doc["_id"]}, {"$set": {"password_hash": hash_password(body.new_password), "password_updated_at": now_iso()}})
    return {"ok": True, "message": "Password aggiornata"}


def _super_out(u: dict) -> dict:
    return {"id": str(u["_id"]), "email": u["email"], "name": u.get("name", ""), "attivo": u.get("attivo") is not False,
            "password_impostata": bool(u.get("password_hash")), "created_at": u.get("created_at")}


@router.get("/platform/superadmins", dependencies=[Depends(require_superadmin)])
async def list_superadmins():
    return [_super_out(u) for u in await raw_db.users.find({"is_superadmin": True}).sort("created_at", 1).to_list(100)]


@router.post("/platform/superadmins")
async def add_superadmin(body: SuperIn, me: dict = Depends(require_superadmin)):
    email = body.email.strip().lower()
    if not EMAIL_RX.match(email):
        raise HTTPException(status_code=422, detail={"message": "Email non valida", "fields": {"email": "Email non valida"}})
    user = await raw_db.users.find_one({"email": email})
    if user and user.get("is_superadmin") and user.get("attivo") is not False:
        raise HTTPException(status_code=422, detail={"message": "Già super-amministratore", "fields": {"email": "Già super-amministratore"}})
    if user:
        await raw_db.users.update_one({"_id": user["_id"]}, {"$set": {"is_superadmin": True, "attivo": True}})
    else:
        user = {"email": email, "name": body.name.strip() or email.split("@")[0], "password_hash": hash_password(secrets.token_urlsafe(24)),
                "is_superadmin": True, "attivo": True, "created_at": now_iso(), "invited_by": me["id"]}
        user["_id"] = (await raw_db.users.insert_one(user)).inserted_id
    token = await _issue_token(user, "invite", INVITE_TTL)
    try:
        await _send_invite(user, token, me["name"] or me["email"])
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Super-amministratore aggiunto ma email non inviata: {e}")
    return _super_out(await raw_db.users.find_one({"_id": user["_id"]}))


@router.post("/platform/superadmins/{uid}/disattiva")
async def disable_superadmin(uid: str, me: dict = Depends(require_superadmin)):
    if uid == me["id"]:
        raise HTTPException(status_code=422, detail="Non puoi disattivare il tuo utente")
    if await raw_db.users.count_documents({"is_superadmin": True, "attivo": {"$ne": False}}) <= 1:
        raise HTTPException(status_code=422, detail="Deve restare almeno un super-amministratore attivo")
    u = await raw_db.users.find_one_and_update({"_id": oid(uid), "is_superadmin": True}, {"$set": {"attivo": False}}, return_document=True)
    if not u:
        raise HTTPException(status_code=404, detail="Utente non trovato")
    return _super_out(u)
