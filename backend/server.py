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

from core import client, for_each_tenant, raw_db, set_tenant  # noqa: E402
from migrate_tenancy import fix_tenant_defaults, ensure_default_tenant, ensure_superadmin, migrate_to_tenancy  # noqa: E402
from routes_platform import router as platform_router  # noqa: E402
from routes_demo import router as demo_router  # noqa: E402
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
          checkin_router, clusters_router, settings_router, tracking_router, users_router, reports_router, followups_router, confronto_router, registration_router, platform_router, demo_router):
    api_router.include_router(r)
app.include_router(api_router)

app.add_middleware(CORSMiddleware, allow_credentials=False, allow_origins=os.environ["CORS_ORIGINS"].split(","),
                   allow_methods=["*"], allow_headers=["*"])


async def _startup_tasks():
    tenant = await ensure_default_tenant()
    await seed_users()
    await migrate_to_tenancy()
    await ensure_indexes()
    await ensure_superadmin()
    try:
        await asyncio.to_thread(init_storage)
    except Exception as e:
        logger.error(f"Storage init failed: {e}")
    set_tenant(tenant)
    await seed_demo()
    await seed_phase3()
    await seed_phase4()
    set_tenant(None)
    await migrate_to_tenancy()
    await seed_phase5()
    await fix_tenant_defaults()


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
