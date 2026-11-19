import hashlib
import logging
import os

from core import PUBLIC_APP_URL, hash_password, now_iso, raw_db
from tenancy import DEFAULT_SLUG, TENANT_COLLECTIONS

logger = logging.getLogger("migrazione")


async def ensure_default_tenant() -> dict:
    t = await raw_db.tenants.find_one({"slug": DEFAULT_SLUG})
    if not t:
        t = {"nome": "Atelier Signore", "slug": DEFAULT_SLUG, "stato": "attivo", "custom_host": None, "created_at": now_iso()}
        t["_id"] = (await raw_db.tenants.insert_one(t)).inserted_id
        logger.info("Creato cliente %s", DEFAULT_SLUG)
    return t


async def migrate_to_tenancy() -> dict:
    """Idempotent: assigns every legacy doc/user without tenant to Atelier Signore, logging counts."""
    t = await ensure_default_tenant()
    tid = str(t["_id"])
    before = {c: await raw_db[c].count_documents({}) for c in sorted(TENANT_COLLECTIONS)}
    assigned = {}
    for c in sorted(TENANT_COLLECTIONS):
        res = await raw_db[c].update_many({"tenant_id": {"$exists": False}}, {"$set": {"tenant_id": tid}})
        assigned[c] = res.modified_count
    memberships = 0
    async for u in raw_db.users.find({"is_superadmin": {"$ne": True}, "role": {"$in": ["admin", "operatore"]}}):
        uid = str(u["_id"])
        if await raw_db.memberships.find_one({"user_id": uid}):
            continue
        m = {"user_id": uid, "tenant_id": tid, "role": u["role"], "puo_fuori_lista": bool(u.get("puo_fuori_lista")),
             "attivo": u.get("attivo", True) is not False, "created_at": now_iso()}
        for k in ("digest_attivo", "digest_email"):
            if k in u:
                m[k] = u[k]
        await raw_db.memberships.insert_one(m)
        memberships += 1
    after = {c: await raw_db[c].count_documents({}) for c in sorted(TENANT_COLLECTIONS)}
    orphans = {c: await raw_db[c].count_documents({"tenant_id": {"$exists": False}}) for c in sorted(TENANT_COLLECTIONS)}
    result = {"tenant": DEFAULT_SLUG, "before": before, "after": after, "assigned": assigned, "memberships_created": memberships,
              "orphans": orphans, "zero_loss": before == after and not any(orphans.values())}
    if any(assigned.values()) or memberships:
        await raw_db.meta.insert_one({"type": "migration_v5", "at": now_iso(), **result})
    logger.info("Migrazione multi-tenant: %s", result)
    return result


async def ensure_superadmin():
    email, pwd = os.environ.get("SUPERADMIN_EMAIL"), os.environ.get("SUPERADMIN_PASSWORD")
    if not (email and pwd):
        logger.warning("SUPERADMIN_EMAIL/SUPERADMIN_PASSWORD non impostati: super-admin non creato")
        return
    email = email.strip().lower()
    fingerprint = hashlib.sha256(f"{email}\n{pwd}".encode()).hexdigest()
    rec = await raw_db.meta.find_one({"_id": "superadmin_env"}) or {}
    user = await raw_db.users.find_one({"email": email})
    if not user:
        await raw_db.users.insert_one({"email": email, "password_hash": hash_password(pwd), "name": "Studio Nouvelle",
                                       "is_superadmin": True, "attivo": True, "created_at": now_iso()})
        logger.info("Super-admin creato da variabili d'ambiente")
    elif rec.get("fingerprint") != fingerprint:
        await raw_db.users.update_one({"_id": user["_id"]}, {"$set": {"password_hash": hash_password(pwd), "is_superadmin": True, "attivo": True,
                                                                      "password_updated_at": now_iso()}})
        await raw_db.login_attempts.delete_one({"identifier": email})
        logger.info("Password super-admin riallineata alle variabili d'ambiente")
    else:
        await raw_db.users.update_one({"_id": user["_id"]}, {"$set": {"is_superadmin": True}})
    if rec.get("fingerprint") != fingerprint:
        await raw_db.meta.update_one({"_id": "superadmin_env"}, {"$set": {"type": "superadmin_env", "fingerprint": fingerprint, "email": email,
                                                                           "applied_at": now_iso()}}, upsert=True)


def is_preview() -> bool:
    return "preview.emergentagent.com" in PUBLIC_APP_URL


async def fix_tenant_defaults():
    """Idempotent: drop stored privacy texts of non-default tenants that still reference Atelier Signore."""
    for t in await raw_db.tenants.find({"slug": {"$ne": DEFAULT_SLUG}}).to_list(1000):
        res = await raw_db.settings.update_many({"tenant_id": str(t["_id"]), "privacy_text": {"$regex": "ateliersignore|Atelier Signore|Casagiove"}},
                                                {"$unset": {"privacy_text": ""}})
        if res.modified_count:
            logger.info("Privacy predefinita rigenerata per %s", t["slug"])
