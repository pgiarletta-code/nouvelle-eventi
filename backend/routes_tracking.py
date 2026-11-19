import base64
import hashlib
import hmac
import json
import os
import time

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse, Response
from core import PUBLIC_APP_URL, db, invite_link, oid, public_ctx
from tracking import record_tracking

router = APIRouter(tags=["tracking"])
PIXEL = base64.b64decode("R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7")
WEBHOOK_TYPES = {"email.delivered": "consegna", "email.opened": "apertura", "email.clicked": "click",
                 "email.bounced": "bounce", "email.complained": "reclamo"}


@router.get("/t/o/{token}.gif", dependencies=[Depends(public_ctx)])
@router.get("/t/{slug}/o/{token}.gif", dependencies=[Depends(public_ctx)])
async def open_pixel(token: str, m: str = "invito"):
    await record_tracking({"token": token}, "apertura", "pixel", m)
    return Response(content=PIXEL, media_type="image/gif", headers={"Cache-Control": "no-store, max-age=0"})


@router.get("/t/c/{token}", dependencies=[Depends(public_ctx)])
@router.get("/t/{slug}/c/{token}", dependencies=[Depends(public_ctx)])
async def click(token: str, m: str = "invito"):
    inv = await record_tracking({"token": token}, "click", "link", m)
    target = invite_link(token) if inv else PUBLIC_APP_URL
    return RedirectResponse(target, status_code=302)


@router.get("/public/unsubscribe/{token}", dependencies=[Depends(public_ctx)])
async def unsubscribe_status(token: str):
    inv = await db.invitations.find_one({"token": token}, {"contact_id": 1})
    if not inv:
        raise HTTPException(status_code=404, detail="Link non valido")
    contact = await db.contacts.find_one({"_id": oid(inv["contact_id"])}, {"nome": 1, "consenso_newsletter": 1}) or {}
    return {"nome": contact.get("nome", ""), "iscritto": bool(contact.get("consenso_newsletter"))}


@router.post("/public/unsubscribe/{token}", dependencies=[Depends(public_ctx)])
async def unsubscribe(token: str):
    if not await record_tracking({"token": token}, "disiscrizione", "link"):
        raise HTTPException(status_code=404, detail="Link non valido")
    return {"ok": True, "message": "Disiscrizione completata"}


def _verify_svix(secret: str, headers, body: bytes) -> bool:
    msg_id, ts, sigs = headers.get("svix-id"), headers.get("svix-timestamp"), headers.get("svix-signature", "")
    if not (msg_id and ts and sigs) or abs(time.time() - int(ts)) > 300:
        return False
    key = base64.b64decode(secret.split("_", 1)[1] if secret.startswith("whsec_") else secret)
    expected = base64.b64encode(hmac.new(key, f"{msg_id}.{ts}.".encode() + body, hashlib.sha256).digest()).decode()
    return any(hmac.compare_digest(expected, s.split(",", 1)[-1]) for s in sigs.split())


@router.post("/webhooks/email")
async def email_webhook(request: Request):
    """Resend-compatible (Svix-signed) webhook. Active only when EMAIL_WEBHOOK_SECRET is configured."""
    secret = os.environ.get("EMAIL_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(status_code=503, detail="Webhook non configurato: il provider email gestito non invia eventi di consegna")
    body = await request.body()
    if not _verify_svix(secret, request.headers, body):
        raise HTTPException(status_code=401, detail="Firma non valida")
    payload = json.loads(body or b"{}")
    tipo = WEBHOOK_TYPES.get(payload.get("type"))
    email_id = (payload.get("data") or {}).get("email_id")
    if not tipo or not email_id:
        return {"ok": True, "ignorato": True}
    inv = await record_tracking({"invii.message_id": email_id}, tipo, "webhook")
    return {"ok": True, "registrato": bool(inv)}
