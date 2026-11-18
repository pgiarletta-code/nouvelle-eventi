import asyncio
import logging
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from core import db, now_iso, oid
from models import Event

logger = logging.getLogger(__name__)
CLOSED = ("evento_annullato", "evento_concluso", "evento_archiviato")
OFFER_HOURS = 24


@asynccontextmanager
async def event_lock(event_id: str):
    """Cross-process mutex in Mongo (unique _id) so capacity checks are atomic."""
    key = f"event:{event_id}"
    deadline = time.monotonic() + 10
    while True:
        try:
            await db.locks.insert_one({"_id": key, "at": datetime.now(timezone.utc)})
            break
        except DuplicateKeyError:
            await db.locks.delete_one({"_id": key, "at": {"$lt": datetime.now(timezone.utc) - timedelta(seconds=15)}})
            if time.monotonic() > deadline:
                raise HTTPException(status_code=503, detail="Sistema occupato, riprova tra qualche secondo")
            await asyncio.sleep(0.02)
    try:
        yield
    finally:
        await db.locks.delete_one({"_id": key})


async def occupancy(event_id: str, exclude_id: str | None = None) -> tuple[int, dict]:
    """Seats (guest + companions) held by confirmed/entered invites and active waiting-list offers."""
    query = {"event_id": event_id, "$or": [{"stato": {"$in": ["confermato", "entrato"]}},
                                           {"stato": "in_attesa", "offerta_scadenza": {"$gt": now_iso()}}]}
    if exclude_id:
        query["_id"] = {"$ne": oid(exclude_id)}
    total, per = 0, {}
    for d in await db.invitations.find(query, {"accompagnatori": 1, "session_id": 1}).to_list(20000):
        seats = 1 + (d.get("accompagnatori") or 0)
        total += seats
        if d.get("session_id"):
            per[d["session_id"]] = per.get(d["session_id"], 0) + seats
    return total, per


def full_error(code: str):
    msg = "Sessione al completo" if code == "sessione_completa" else "Posti esauriti"
    return HTTPException(status_code=409, detail={"message": msg, "code": code, "waitlist": True})


async def check_fit(ev: Event, inv_id: str | None, session_id: str | None, accompagnatori: int) -> None:
    total, per = await occupancy(ev.id, inv_id)
    need = 1 + accompagnatori
    s = next((x for x in ev.sessioni if x["id"] == session_id), None) if session_id else None
    if s and s.get("capienza") and per.get(session_id, 0) + need > s["capienza"]:
        raise full_error("sessione_completa")
    if ev.max_partecipanti and total + need > ev.max_partecipanti:
        raise full_error("posti_esauriti")


def seats_left(ev: Event, total: int, per: dict) -> dict:
    return {s["id"]: (max(0, s["capienza"] - per.get(s["id"], 0)) if s.get("capienza") else None) for s in ev.sessioni} | {
        "_evento": max(0, ev.max_partecipanti - total) if ev.max_partecipanti else None}


async def process_waitlist(event_id: str) -> list[str]:
    """Offer freed seats to the queue (FIFO, first that fits) and email them."""
    from channels import send_kind_email
    ev = Event.from_mongo(await db.events.find_one({"_id": oid(event_id)}))
    if not ev or ev.stato in CLOSED:
        return []
    offered = []
    async with event_lock(event_id):
        now = datetime.now(timezone.utc)
        queue = await db.invitations.find({"event_id": event_id, "stato": "in_attesa", "offerta_scadenza": None}).sort("attesa_dal", 1).to_list(5000)
        total, per = await occupancy(event_id)
        sessions = {s["id"]: s for s in ev.sessioni}
        for d in queue:
            need, sid = 1 + (d.get("accompagnatori") or 0), d.get("session_id")
            cap = sessions.get(sid, {}).get("capienza") if sid else None
            if cap and per.get(sid, 0) + need > cap:
                continue
            if ev.max_partecipanti and total + need > ev.max_partecipanti:
                continue
            start_iso = (sessions.get(sid) or {}).get("inizio") or ev.data_inizio
            start = datetime.fromisoformat(start_iso)
            if start <= now:
                continue
            exp = min(now + timedelta(hours=OFFER_HOURS), start).isoformat()
            await db.invitations.update_one({"_id": d["_id"], "stato": "in_attesa"}, {"$set": {"offerta_scadenza": exp, "offerta_inviata_at": now.isoformat()}})
            total += need
            if sid:
                per[sid] = per.get(sid, 0) + need
            offered.append((d["_id"], exp))
    for _id, exp in offered:
        err = await send_kind_email(_id, "posto_liberato", {"scadenza": exp})
        await db.invitations.update_one({"_id": _id}, {"$set": {"offerta_email_errore": err}})
        if err:
            logger.warning(f"Offerta lista d'attesa {_id}: email non inviata ({err})")
    return [str(i) for i, _ in offered]


async def expire_offers(event_id: str | None = None) -> int:
    query = {"stato": "in_attesa", "offerta_scadenza": {"$ne": None, "$lte": now_iso()}}
    if event_id:
        query["event_id"] = event_id
    expired = await db.invitations.find(query, {"event_id": 1}).to_list(5000)
    events = set()
    for d in expired:
        res = await db.invitations.update_one({"_id": d["_id"], "stato": "in_attesa"}, {"$set": {
            "stato": "annullato", "annullato_at": now_iso(), "annullato_motivo": "Offerta lista d'attesa scaduta",
            "offerta_scadenza": None, "attesa_dal": None}})
        if res.modified_count:
            events.add(d["event_id"])
    for eid in events:
        await process_waitlist(eid)
    return len(expired)


async def queue_position(inv: dict) -> int | None:
    if inv.get("stato") != "in_attesa" or not inv.get("attesa_dal"):
        return None
    ahead = await db.invitations.count_documents({"event_id": inv["event_id"], "stato": "in_attesa", "attesa_dal": {"$lt": inv["attesa_dal"]}})
    return ahead + 1
