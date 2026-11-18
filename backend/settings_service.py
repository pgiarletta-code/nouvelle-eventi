import os

from fastapi import HTTPException

from core import PUBLIC_APP_URL, db

DEFAULT_PRIVACY = """Informativa sul trattamento dei dati personali (art. 13 Reg. UE 2016/679)

Titolare del trattamento è Atelier Signore, Via Appia 395, 81022 Casagiove (CE) – info@ateliersignore.it.

I dati forniti (nome, cognome, email, telefono, data delle nozze, preferenze di partecipazione) sono trattati esclusivamente per la gestione dell'invito, della conferma di partecipazione e dell'accesso all'evento. Il QR code personale contiene solo un codice casuale e nessun dato personale in chiaro.

I dati sono conservati per il tempo necessario alla gestione dell'evento e alla relazione commerciale, nel rispetto dei consensi espressi. In qualsiasi momento è possibile chiedere accesso, rettifica o cancellazione dei dati e revocare il consenso alle comunicazioni scrivendo a info@ateliersignore.it oppure usando il link di disiscrizione presente nelle email.

Testo da verificare e completare a cura del titolare del trattamento."""

DEFAULTS = {
    "sender_name": os.environ["EMAIL_FROM_NAME"],
    "privacy_text": DEFAULT_PRIVACY,
    "logo_path": None,
    "atelier_indirizzi": "Via Appia, 395 – 81022 Casagiove (CE)\nVia Calabritto, 20 – 80121 Napoli",
    "atelier_telefono": "+39 0823 49 60 44 · +39 081 03 24 451",
    "atelier_email": "info@ateliersignore.it",
    "atelier_orari": "Lunedì 14.00/18.00 · Martedì–sabato 9.00/13.00 – 14.00/18.00 (Napoli su appuntamento)",
}
EDITABLE = ("sender_name", "privacy_text", "atelier_indirizzi", "atelier_telefono", "atelier_email", "atelier_orari")
DEFAULT_LOGO = "/brand/logo.png"


async def get_settings() -> dict:
    doc = await db.settings.find_one({"_id": "app"}) or {}
    return {**DEFAULTS, **{k: v for k, v in doc.items() if k != "_id" and v not in (None, "")}}


async def update_settings(data: dict) -> dict:
    clean = {k: (str(v).strip() if v is not None else "") for k, v in data.items() if k in EDITABLE}
    if "sender_name" in clean and not clean["sender_name"]:
        raise HTTPException(status_code=422, detail={"message": "Il nome mittente è obbligatorio", "fields": {"sender_name": "Il nome mittente è obbligatorio"}})
    await db.settings.update_one({"_id": "app"}, {"$set": clean}, upsert=True)
    return await get_settings()


def logo_rel(settings: dict) -> str:
    return f"/api/files/{settings['logo_path']}" if settings.get("logo_path") else DEFAULT_LOGO


def logo_abs(settings: dict) -> str:
    return f"{PUBLIC_APP_URL}{logo_rel(settings)}"


def tracking_capabilities() -> dict:
    webhook = bool(os.environ.get("EMAIL_WEBHOOK_SECRET"))
    return {
        "consegna": webhook, "apertura": True, "click": True, "bounce": webhook, "reclamo": webhook, "disiscrizione": True,
    }
