from datetime import datetime, timezone
import subprocess
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")

import asyncio  # noqa: E402
import logging  # noqa: E402
import os  # noqa: E402
from contextlib import suppress  # noqa: E402

from fastapi import APIRouter, FastAPI  # noqa: E402
from pymongo import ASCENDING, DESCENDING, IndexModel  # noqa: E402
from starlette.middleware.cors import CORSMiddleware  # noqa: E402

from core import clean_env, client, for_each_tenant, raw_db, set_tenant  # noqa: E402
from migrate_tenancy import fix_tenant_defaults, ensure_default_tenant, ensure_superadmin, migrate_to_tenancy  # noqa: E402
from routes_platform import router as platform_router  # noqa: E402
from routes_demo import router as demo_router  # noqa: E402
from routes_password import router as password_router  # noqa: E402
from seed_phase5 import seed_phase5  # noqa: E402
from routes_auth import router as auth_router  # noqa: E402
from routes_checkin import router as checkin_router  # noqa: E402
from routes_contacts import router as contacts_router  # noqa: E402
from routes_events import router as events_router  # noqa: E402
from routes_invitations import router as invitations_router  # noqa: E402
from routes_public import router as public_router  # noqa: E402
from seed_demo import seed_demo, seed_users  # noqa: E402
from routes_audience import router as audience_router  # noqa: E402
from routes_clusters import router as clusters_router  # noqa: E402
from routes_sessions import router as sessions_router  # noqa: E402
from routes_settings import router as settings_router  # noqa: E402
from routes_tracking import router as tracking_router  # noqa: E402
from routes_users import router as users_router  # noqa: E402
from routes_reports import router as reports_router  # noqa: E402
from routes_followups import router as followups_router  # noqa: E402
from seed_phase3 import seed_phase3  # noqa: E402
from seed_phase4 import seed_phase4  # noqa: E402
from routes_reports import confronto_router  # noqa: E402
from routes_registration import router as registration_router  # noqa: E402
from digest import send_followup_digest  # noqa: E402
from apscheduler.schedulers.asyncio import AsyncIOScheduler  # noqa: E402
from apscheduler.triggers.cron import CronTrigger  # noqa: E402
from capacity import expire_offers  # noqa: E402
from reminders import daily_reminder_job  # noqa: E402
from storage import init_storage  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)

INDEXES: dict[str, list[IndexModel]] = {
    "users": [IndexModel([("email", ASCENDING)], name="email", unique=True)],
    "login_attempts": [IndexModel([("identifier", ASCENDING)], name="identifier")],
    "contacts": [
        IndexModel([("tenant_id", ASCENDING), ("email", ASCENDING)], name="tenant_email"),
        IndexModel([("tenant_id", ASCENDING), ("telefono_norm", ASCENDING)], name="tenant_telefono_norm"),
        IndexModel([("cognome", ASCENDING), ("nome", ASCENDING)], name="cognome_nome"),
        IndexModel([("external_crm_id", ASCENDING)], name="external_crm_id", sparse=True),
    ],
    "events": [
        IndexModel([("tenant_id", ASCENDING), ("codice", ASCENDING)], name="tenant_codice", unique=True),
        IndexModel([("tenant_id", ASCENDING), ("stato", ASCENDING)], name="tenant_stato"),
        IndexModel([("data_inizio", DESCENDING)], name="data_inizio"),
    ],
    "invitations": [
        IndexModel([("token", ASCENDING)], name="token", unique=True),
        IndexModel([("tenant_id", ASCENDING), ("alt_code", ASCENDING)], name="tenant_alt_code", unique=True),
        IndexModel([("tenant_id", ASCENDING), ("stato", ASCENDING)], name="tenant_stato"),
        IndexModel([("event_id", ASCENDING), ("contact_id", ASCENDING)], name="event_contact", unique=True),
        IndexModel([("contact_id", ASCENDING)], name="contact_id"),
        IndexModel([("event_id", ASCENDING), ("stato", ASCENDING), ("attesa_dal", ASCENDING)], name="event_stato_attesa"),
        IndexModel([("invii.message_id", ASCENDING)], name="invii_message_id", sparse=True),
    ],
    "clusters": [IndexModel([("tenant_id", ASCENDING), ("nome", ASCENDING)], name="tenant_nome", unique=True)],
    "checkin_logs": [IndexModel([("event_id", ASCENDING), ("at", DESCENDING)], name="event_at"), IndexModel([("tenant_id", ASCENDING), ("esito", ASCENDING)], name="tenant_esito")],
    "rate_limits": [IndexModel([("expire_at", ASCENDING)], name="ttl", expireAfterSeconds=0), IndexModel([("ip", ASCENDING), ("scope", ASCENDING), ("at", ASCENDING)], name="ip_scope_at")],
    "anomalies": [IndexModel([("event_id", ASCENDING), ("at", DESCENDING)], name="event_at")],
    "followups": [IndexModel([("event_id", ASCENDING), ("stato", ASCENDING)], name="event_stato"),
                  IndexModel([("contact_id", ASCENDING)], name="contact_id")],
    "files": [IndexModel([("storage_path", ASCENDING)], name="storage_path")],
    "settings": [IndexModel([("tenant_id", ASCENDING)], name="tenant_id")],
    "tenants": [IndexModel([("slug", ASCENDING)], name="slug", unique=True),
                IndexModel([("custom_host", ASCENDING)], name="custom_host", unique=True, partialFilterExpression={"custom_host": {"$type": "string"}})],
    "memberships": [IndexModel([("user_id", ASCENDING), ("tenant_id", ASCENDING)], name="user_tenant", unique=True),
                    IndexModel([("tenant_id", ASCENDING)], name="tenant_id")],
    "audit_log": [IndexModel([("tenant_id", ASCENDING), ("at", DESCENDING)], name="tenant_at")],
    "password_reset_tokens": [IndexModel([("token_hash", ASCENDING)], name="token_hash", unique=True), IndexModel([("expires_at", ASCENDING)], name="expires_at_ttl", expireAfterSeconds=0)],
    "demo_requests": [IndexModel([("created_at", DESCENDING)], name="created_at"), IndexModel([("stato", ASCENDING)], name="stato")],
}
LEGACY_INDEXES = {"events": ["codice"], "invitations": ["alt_code"], "clusters": ["nome"], "contacts": ["email", "telefono_norm"]}


async def ensure_indexes() -> None:
    for collection, names in LEGACY_INDEXES.items():
        existing = await raw_db[collection].index_information()
        for name in names:
            if name in existing:
                await raw_db[collection].drop_index(name)
                logger.info("Indice globale %s.%s rimosso (sostituito da indice per cliente)", collection, name)
    for collection, models in INDEXES.items():
        for model in models:
            try:
                await raw_db[collection].create_indexes([model])
            except Exception as exc:
                logger.error("ensure_indexes(%s.%s): %s", collection, model.document["name"], exc)


app = FastAPI(title="Nouvelle Eventi – Gestione Eventi multi-cliente", version="1.0.0",
              openapi_url="/api/openapi.json", docs_url="/api/docs", redoc_url=None)
api_router = APIRouter(prefix="/api")


@api_router.get("/")
async def root():
    return {"app": "Nouvelle Eventi – Gestione Eventi", "status": "ok"}


for r in (auth_router, contacts_router, audience_router, events_router, sessions_router, invitations_router, public_router,
          checkin_router, clusters_router, settings_router, tracking_router, users_router, reports_router, followups_router, confronto_router, registration_router, platform_router, demo_router, password_router):
    api_router.include_router(r)
app.include_router(api_router)

app.add_middleware(CORSMiddleware, allow_credentials=False, allow_origins=os.environ["CORS_ORIGINS"].split(","),
                   allow_methods=["*"], allow_headers=["*"])


STARTUP_STATUS: dict = {}


async def _step(name, fn, *args):
    """Run one startup step; a failure is logged and recorded but never blocks the following steps."""
    try:
        res = fn(*args)
        if asyncio.iscoroutine(res):
            res = await res
        STARTUP_STATUS[name] = "ok"
        return res
    except Exception as e:
        STARTUP_STATUS[name] = f"errore: {type(e).__name__}"
        logger.exception("Startup step %s failed", name)


async def _startup_tasks():
    tenant = await _step("tenant_default", ensure_default_tenant)
    await _step("superadmin", ensure_superadmin)
    await _step("seed_users", seed_users)
    await _step("migrazione", migrate_to_tenancy)
    await _step("indici", ensure_indexes)
    await _step("storage", asyncio.to_thread, init_storage)
    set_tenant(tenant)
    await _step("seed_demo", seed_demo)
    await _step("seed_phase3", seed_phase3)
    await _step("seed_phase4", seed_phase4)
    set_tenant(None)
    await _step("migrazione_2", migrate_to_tenancy)
    await _step("seed_phase5", seed_phase5)
    await _step("fix_tenant_defaults", fix_tenant_defaults)
    STARTUP_STATUS["completato_at"] = datetime.now(timezone.utc).isoformat()


def _build_version() -> str:
    try:
        sha = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=str(Path(__file__).parent), capture_output=True, text=True, timeout=5).stdout.strip()
        if sha:
            return sha
    except Exception:
        pass
    return datetime.fromtimestamp(Path(__file__).stat().st_mtime, timezone.utc).strftime("%Y%m%d%H%M%S")


BUILD_VERSION = _build_version()


def _mask(email: str) -> str:
    if "@" not in email:
        return ""
    user, dom = email.split("@", 1)
    return f"{user[:2]}***@{dom}"


@app.get("/api/health", tags=["diagnostica"])
async def health():
    rec = await raw_db.meta.find_one({"_id": "superadmin_env"}) or {}
    email, pwd = clean_env("SUPERADMIN_EMAIL").lower(), clean_env("SUPERADMIN_PASSWORD")
    user = await raw_db.users.find_one({"email": email}) if email else None
    return {"status": "ok", "version": BUILD_VERSION, "startup": STARTUP_STATUS,
            "superadmin_env": {"env_present": bool(email and pwd), "email": _mask(email), "applied_at": rec.get("applied_at"),
                               "applied_email": _mask(rec.get("email", "")), "user_exists": bool(user and user.get("is_superadmin")),
                               "user_active": bool(user and user.get("attivo") is not False)}}


@app.on_event("startup")
async def startup():
    app.state.startup_task = asyncio.create_task(_startup_tasks())
    scheduler = AsyncIOScheduler(timezone="Europe/Rome")
    scheduler.add_job(for_each_tenant, args=[daily_reminder_job], trigger= CronTrigger(hour=9, minute=0, timezone="Europe/Rome"), id="promemoria", replace_existing=True)
    scheduler.add_job(for_each_tenant, args=[send_followup_digest], trigger= CronTrigger(hour=8, minute=0, timezone="Europe/Rome"), id="riepilogo_followup", replace_existing=True)
    scheduler.add_job(for_each_tenant, "interval", args=[expire_offers], minutes=5, id="scadenza_offerte", replace_existing=True)
    scheduler.start()
    app.state.scheduler = scheduler


@app.on_event("shutdown")
async def shutdown():
    app.state.scheduler.shutdown(wait=False)
    app.state.startup_task.cancel()
    with suppress(asyncio.CancelledError):
        await app.state.startup_task
    client.close()
