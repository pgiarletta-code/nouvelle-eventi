import re
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import active_memberships, create_access_token, db, get_current_user, now_iso, oid, raw_db, tenant_public, user_public, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])


class LoginIn(BaseModel):
    email: str
    password: str


@router.post("/login")
async def login(body: LoginIn):
    email = body.email.strip().lower()
    attempt = await db.login_attempts.find_one({"identifier": email})
    if attempt and attempt.get("count", 0) >= 5:
        if attempt.get("locked_until", "") > datetime.now(timezone.utc).isoformat():
            raise HTTPException(status_code=429, detail="Troppi tentativi, riprova tra 15 minuti")
        await db.login_attempts.delete_one({"identifier": email})
    user = await db.users.find_one({"email": email}) or await db.users.find_one(
        {"email": {"$regex": f"^\\s*{re.escape(email)}\\s*$", "$options": "i"}})
    if not user or not verify_password(body.password, user["password_hash"]):
        locked = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        await db.login_attempts.update_one({"identifier": email}, {"$inc": {"count": 1}, "$set": {"locked_until": locked}}, upsert=True)
        raise HTTPException(status_code=401, detail="Credenziali non valide")
    if user.get("attivo") is False:
        raise HTTPException(status_code=403, detail="Utente disattivato")
    await db.login_attempts.delete_one({"identifier": email})
    uid = str(user["_id"])
    if user.get("is_superadmin"):
        return {"token": create_access_token(uid, email), "next": "piattaforma",
                "user": {**user_public(user), "role": "superadmin", "is_superadmin": True, "tenant": None}}
    ms = await active_memberships(user)
    usable = [m for m in ms if m["tenant"].get("stato", "attivo") == "attivo"]
    if not usable:
        if ms:
            raise HTTPException(status_code=403, detail="Cliente sospeso")
        disabled = await raw_db.memberships.count_documents({"user_id": uid, "attivo": False})
        raise HTTPException(status_code=403, detail="Utente disattivato" if disabled else "Nessun cliente associato al tuo account")
    if len(usable) == 1:
        m = usable[0]
        return {"token": create_access_token(uid, email, str(m["tenant"]["_id"])), "next": "area",
                "user": {**user_public(user, m), "is_superadmin": False, "tenant": tenant_public(m["tenant"])}}
    return {"token": create_access_token(uid, email), "next": "scegli-cliente", "tenants": [tenant_public(m["tenant"]) for m in usable],
            "user": {**user_public(user), "role": "none", "is_superadmin": False, "tenant": None}}


class SelectIn(BaseModel):
    tenant_id: str


@router.post("/select-tenant")
async def select_tenant(body: SelectIn, user: dict = Depends(get_current_user)):
    tenant = await raw_db.tenants.find_one({"_id": oid(body.tenant_id)})
    if not tenant:
        raise HTTPException(status_code=404, detail="Cliente non trovato")
    if user["is_superadmin"]:
        await raw_db.audit_log.insert_one({"tenant_id": body.tenant_id, "user_id": user["id"], "user_name": user["name"] or user["email"],
                                           "method": "ENTRA", "path": f"Accesso come Studio Nouvelle a {tenant['nome']}", "at": now_iso()})
    else:
        if tenant.get("stato", "attivo") != "attivo":
            raise HTTPException(status_code=403, detail="Cliente sospeso")
        if not await raw_db.memberships.find_one({"user_id": user["id"], "tenant_id": body.tenant_id, "attivo": {"$ne": False}}):
            raise HTTPException(status_code=404, detail="Cliente non trovato")
    return {"token": create_access_token(user["id"], user["email"], body.tenant_id)}


@router.post("/exit-tenant")
async def exit_tenant(user: dict = Depends(get_current_user)):
    if not user["is_superadmin"]:
        raise HTTPException(status_code=403, detail="Accesso riservato a Studio Nouvelle")
    return {"token": create_access_token(user["id"], user["email"])}


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    doc = await raw_db.users.find_one({"_id": oid(user["id"])})
    if user["is_superadmin"]:
        tenants = [tenant_public(t) for t in await raw_db.tenants.find({"stato": {"$ne": "archiviato"}}).sort("nome", 1).to_list(500)]
    else:
        tenants = [tenant_public(m["tenant"]) for m in await active_memberships(doc) if m["tenant"].get("stato", "attivo") == "attivo"]
    return {**user, "tenants": tenants}


@router.post("/logout")
async def logout():
    return {"ok": True}
