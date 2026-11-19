import re
from contextvars import ContextVar
from typing import Optional

from fastapi import HTTPException, Request

TENANT_COLLECTIONS = {"contacts", "events", "invitations", "checkin_logs", "clusters", "followups", "anomalies", "settings", "digest_log"}
DEFAULT_SLUG = "atelier-signore"
SLUG_RX = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RESERVED = {"api", "invito", "iscrizione", "disiscrizione", "privacy", "login", "eventi", "contatti", "check-in", "live", "utenti",
            "impostazioni", "follow-up", "confronto", "piattaforma", "scegli-cliente", "static", "brand", "assets"}
_tenant: ContextVar[Optional[dict]] = ContextVar("tenant", default=None)


def set_tenant(tenant: Optional[dict]):
    _tenant.set(tenant)


def current_tenant() -> Optional[dict]:
    return _tenant.get()


def tenant_slug() -> Optional[str]:
    t = _tenant.get()
    return t["slug"] if t else None


def _tid() -> Optional[str]:
    t = _tenant.get()
    return str(t["_id"]) if t else None


class TenantCollection:
    """Injects tenant_id into every query/insert when a tenant is active (central isolation)."""

    def __init__(self, coll):
        self._c = coll

    def __getattr__(self, name):
        return getattr(self._c, name)

    def _q(self, flt: Optional[dict]) -> dict:
        tid = _tid()
        flt = dict(flt or {})
        if tid and "tenant_id" not in flt:
            flt["tenant_id"] = tid
        return flt

    def _doc(self, doc: dict) -> dict:
        tid = _tid()
        if tid:
            doc.setdefault("tenant_id", tid)
        return doc

    def find(self, flt=None, *a, **kw):
        return self._c.find(self._q(flt), *a, **kw)

    async def find_one(self, flt=None, *a, **kw):
        return await self._c.find_one(self._q(flt), *a, **kw)

    async def count_documents(self, flt=None, *a, **kw):
        return await self._c.count_documents(self._q(flt), *a, **kw)

    async def distinct(self, key, flt=None, *a, **kw):
        return await self._c.distinct(key, self._q(flt), *a, **kw)

    def aggregate(self, pipeline, *a, **kw):
        tid = _tid()
        return self._c.aggregate(([{"$match": {"tenant_id": tid}}] if tid else []) + list(pipeline), *a, **kw)

    async def insert_one(self, doc, *a, **kw):
        return await self._c.insert_one(self._doc(doc), *a, **kw)

    async def insert_many(self, docs, *a, **kw):
        return await self._c.insert_many([self._doc(d) for d in docs], *a, **kw)

    async def update_one(self, flt, *a, **kw):
        return await self._c.update_one(self._q(flt), *a, **kw)

    async def update_many(self, flt, *a, **kw):
        return await self._c.update_many(self._q(flt), *a, **kw)

    async def find_one_and_update(self, flt, *a, **kw):
        return await self._c.find_one_and_update(self._q(flt), *a, **kw)

    async def find_one_and_delete(self, flt, *a, **kw):
        return await self._c.find_one_and_delete(self._q(flt), *a, **kw)

    async def delete_one(self, flt, *a, **kw):
        return await self._c.delete_one(self._q(flt), *a, **kw)

    async def delete_many(self, flt, *a, **kw):
        return await self._c.delete_many(self._q(flt), *a, **kw)


class TenantDB:
    def __init__(self, raw):
        self._raw = raw

    def __getattr__(self, name):
        coll = getattr(self._raw, name)
        return TenantCollection(coll) if name in TENANT_COLLECTIONS else coll

    def __getitem__(self, name):
        return self.__getattr__(name)


async def resolve_public_tenant(request: Request, raw):
    """Public pages: slug (path/header) > custom host > token owner > default tenant."""
    slug = request.path_params.get("slug") or request.headers.get("x-tenant-slug") or request.query_params.get("t")
    host = (request.query_params.get("host") or request.headers.get("x-forwarded-host") or request.headers.get("host") or "").split(":")[0].lower()
    tenant = None
    if slug:
        tenant = await raw.tenants.find_one({"slug": slug.lower()})
        if not tenant:
            raise HTTPException(status_code=404, detail="Pagina non disponibile")
    if not tenant and host:
        tenant = await raw.tenants.find_one({"custom_host": host})
    token = request.path_params.get("token")
    if not tenant and token:
        inv = await raw.invitations.find_one({"token": token}, {"tenant_id": 1})
        if inv and inv.get("tenant_id"):
            from bson import ObjectId
            tenant = await raw.tenants.find_one({"_id": ObjectId(inv["tenant_id"])})
    if not tenant:
        tenant = await raw.tenants.find_one({"slug": DEFAULT_SLUG})
    if tenant and tenant.get("stato", "attivo") != "attivo":
        raise HTTPException(status_code=403, detail="Pagina non disponibile")
    set_tenant(tenant)
    return tenant
