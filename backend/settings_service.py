import re
import os

from fastapi import HTTPException

from core import PUBLIC_APP_URL, current_tenant, db
from tenancy import DEFAULT_SLUG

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
EDITABLE = ("sender_name", "privacy_text", "atelier_indirizzi", "atelier_telefono", "atelier_email", "atelier_orari", "colore_primario", "colore_accento", "reply_to", "logo_static")
DEFAULT_LOGO = "/brand/logo.png"


DEFAULT_COLORS = {"colore_primario": "#1A1816", "colore_accento": "#B89758"}
HEX_RX = re.compile(r"^#[0-9A-Fa-f]{6}$")


async def get_settings() -> dict:
    t = current_tenant() or {}
    if not t or t.get("slug") == DEFAULT_SLUG:
        base = {**DEFAULTS, "reply_to": ""}
    else:
        base = {"sender_name": t["nome"], "privacy_text": "", "logo_path": None, "reply_to": "",
                "atelier_indirizzi": "", "atelier_telefono": "", "atelier_email": "", "atelier_orari": ""}
    doc = await db.settings.find_one({}) or {}
    out = {**base, **DEFAULT_COLORS, **{k: v for k, v in doc.items() if k not in ("_id", "tenant_id") and v not in (None, "")}}
    if not out["privacy_text"]:
        out["privacy_text"] = tenant_privacy(t["nome"], out.get("atelier_indirizzi", ""), out.get("atelier_email", ""))
    return {**out, "nome": t.get("nome", "Atelier Signore"), "slug": t.get("slug", DEFAULT_SLUG)}


async def update_settings(data: dict) -> dict:
    clean = {k: (str(v).strip() if v is not None else "") for k, v in data.items() if k in EDITABLE}
    if "sender_name" in clean and not clean["sender_name"]:
        raise HTTPException(status_code=422, detail={"message": "Il nome mittente è obbligatorio", "fields": {"sender_name": "Il nome mittente è obbligatorio"}})
    for k in ("colore_primario", "colore_accento"):
        if clean.get(k) and not HEX_RX.match(clean[k]):
            raise HTTPException(status_code=422, detail={"message": "Colore non valido (formato #RRGGBB)", "fields": {k: "Colore non valido (formato #RRGGBB)"}})
    await db.settings.update_one({}, {"$set": clean}, upsert=True)
    return await get_settings()


def logo_rel(settings: dict) -> str:
    if settings.get("logo_path"):
        return f"/api/files/{settings['logo_path']}"
    if settings.get("logo_static"):
        return settings["logo_static"]
    slug = settings.get("slug")
    return f"/api/public/wordmark.svg?t={slug}" if slug and slug != DEFAULT_SLUG else DEFAULT_LOGO


def logo_abs(settings: dict) -> str:
    return f"{PUBLIC_APP_URL}{logo_rel(settings)}"


def tracking_capabilities() -> dict:
    webhook = bool(os.environ.get("EMAIL_WEBHOOK_SECRET"))
    return {
        "consegna": webhook, "apertura": True, "click": True, "bounce": webhook, "reclamo": webhook, "disiscrizione": True,
    }


def tenant_privacy(nome: str, indirizzi: str = "", email: str = "") -> str:
    """Default privacy notice built from the tenant's own name and contacts."""
    sede = indirizzi.splitlines()[0].strip() if indirizzi.strip() else ""
    titolare = ", ".join(x for x in (nome, sede) if x) + (f" – {email}" if email else "")
    contatto = f"scrivendo a {email}" if email else "contattando il titolare"
    return (DEFAULT_PRIVACY.replace("Atelier Signore, Via Appia 395, 81022 Casagiove (CE) – info@ateliersignore.it", titolare)
            .replace("scrivendo a info@ateliersignore.it", contatto).replace("Atelier Signore", nome))
