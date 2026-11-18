from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from core import create_access_token, db, get_current_user, user_public, verify_password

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
    user = await db.users.find_one({"email": email})
    if not user or not verify_password(body.password, user["password_hash"]):
        locked = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat()
        await db.login_attempts.update_one({"identifier": email}, {"$inc": {"count": 1}, "$set": {"locked_until": locked}}, upsert=True)
        raise HTTPException(status_code=401, detail="Credenziali non valide")
    if user.get("attivo") is False:
        raise HTTPException(status_code=403, detail="Utente disattivato")
    await db.login_attempts.delete_one({"identifier": email})
    uid = str(user["_id"])
    return {"token": create_access_token(uid, email, user["role"]), "user": user_public(user)}


@router.get("/me")
async def me(user: dict = Depends(get_current_user)):
    return user


@router.post("/logout")
async def logout():
    return {"ok": True}
