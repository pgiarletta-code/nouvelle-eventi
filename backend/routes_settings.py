import uuid

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from core import db, now_iso, public_ctx, require_admin
from settings_service import DEFAULT_LOGO, get_settings, logo_rel, tracking_capabilities, update_settings
from storage import APP_NAME, put_object
from tracking import TRACK_LABELS

router = APIRouter(tags=["impostazioni"])


def _out(s: dict) -> dict:
    return {**s, "logo_url": logo_rel(s), "logo_ufficiale_url": DEFAULT_LOGO, "logo_personalizzato": bool(s.get("logo_path")),
            "tracking": [{"tipo": k, "label": v, "disponibile": tracking_capabilities()[k]} for k, v in TRACK_LABELS.items()]}


class SettingsIn(BaseModel):
    sender_name: str | None = None
    privacy_text: str | None = None
    atelier_indirizzi: str | None = None
    atelier_telefono: str | None = None
    atelier_email: str | None = None
    atelier_orari: str | None = None
    colore_primario: str | None = None
    colore_accento: str | None = None
    reply_to: str | None = None


@router.get("/settings", dependencies=[Depends(require_admin)])
async def read_settings():
    return _out(await get_settings())


@router.put("/settings", dependencies=[Depends(require_admin)])
async def write_settings(body: SettingsIn):
    return _out(await update_settings(body.model_dump(exclude_none=True)))


@router.post("/settings/logo", dependencies=[Depends(require_admin)])
async def upload_logo(file: UploadFile = File(...)):
    ext = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}.get(file.content_type or "")
    if not ext:
        raise HTTPException(status_code=422, detail="Formato non supportato: PNG, JPG o WEBP (PNG trasparente consigliato per le email)")
    data = await file.read()
    if len(data) > 4 * 1024 * 1024:
        raise HTTPException(status_code=422, detail="Immagine troppo grande (max 4 MB)")
    try:
        result = await put_object(f"{APP_NAME}/brand/{uuid.uuid4()}.{ext}", data, file.content_type)
    except Exception:
        raise HTTPException(status_code=502, detail="Caricamento logo non riuscito")
    await db.files.insert_one({"storage_path": result["path"], "original_filename": file.filename, "content_type": file.content_type,
                               "size": result.get("size"), "is_deleted": False, "created_at": now_iso()})
    await db.settings.update_one({}, {"$set": {"logo_path": result["path"]}}, upsert=True)
    return _out(await get_settings())


@router.delete("/settings/logo", dependencies=[Depends(require_admin)])
async def reset_logo():
    await db.settings.update_one({}, {"$set": {"logo_path": None}}, upsert=True)
    return _out(await get_settings())


@router.get("/public/settings", dependencies=[Depends(public_ctx)])
async def public_settings():
    s = await get_settings()
    return {"logo_url": logo_rel(s), "privacy_text": s["privacy_text"], "sender_name": s["sender_name"],
            "atelier_indirizzi": s["atelier_indirizzi"], "atelier_telefono": s["atelier_telefono"],
            "atelier_email": s["atelier_email"], "atelier_orari": s["atelier_orari"],
            "colore_primario": s["colore_primario"], "colore_accento": s["colore_accento"], "nome": s["nome"], "slug": s["slug"]}
