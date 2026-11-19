import logging
from datetime import datetime
from html import escape

from pymongo.errors import DuplicateKeyError

from templates import POWERED_BY, themed
from core import PUBLIC_APP_URL, ROME, current_tenant, db, now_iso, oid, raw_db
from emailer import EmailError, send_email
from settings_service import get_settings, logo_abs

logger = logging.getLogger(__name__)
TIPI = {"chiamata": "Chiamata", "appuntamento": "Appuntamento", "preventivo": "Preventivo", "vendita": "Vendita", "altro": "Altro"}


def today_rome() -> str:
    return datetime.now(ROME).date().isoformat()


def _it(d: str | None) -> str:
    return "-".join(reversed(d.split("-"))).replace("-", "/") if d else "—"


async def due_followups() -> list[dict]:
    docs = await db.followups.find({"stato": "da_contattare", "data_scadenza": {"$ne": None, "$lte": today_rome()}}).sort("data_scadenza", 1).to_list(1000)
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(d["contact_id"]) for d in docs]}}, {"nome": 1, "cognome": 1}).to_list(1000)}
    ev_ids = [oid(d["event_id"]) for d in docs if d.get("event_id")]
    events = {str(e["_id"]): e["nome"] for e in await db.events.find({"_id": {"$in": ev_ids}}, {"nome": 1}).to_list(500)}
    return [{"contatto": f"{contacts.get(d['contact_id'], {}).get('nome', '')} {contacts.get(d['contact_id'], {}).get('cognome', '')}".strip(),
             "tipo": TIPI.get(d["tipo"], d["tipo"]), "evento": events.get(d.get("event_id") or "", "—"), "data_scadenza": d["data_scadenza"],
             "scaduto": d["data_scadenza"] < today_rome(), "nota": d.get("nota", "")} for d in docs]


def digest_html(name: str, items: list[dict], settings: dict) -> str:
    rows = "".join(
        f'<tr><td style="padding:10px 8px;border-top:1px solid #EBE3D7">{escape(i["contatto"])}</td>'
        f'<td style="padding:10px 8px;border-top:1px solid #EBE3D7">{escape(i["tipo"])}</td>'
        f'<td style="padding:10px 8px;border-top:1px solid #EBE3D7">{escape(i["evento"])}</td>'
        f'<td style="padding:10px 8px;border-top:1px solid #EBE3D7;white-space:nowrap;color:{"#991B1B" if i["scaduto"] else "#1A1816"}">{_it(i["data_scadenza"])}{" · scaduto" if i["scaduto"] else ""}</td>'
        f'<td style="padding:10px 8px;border-top:1px solid #EBE3D7;color:#57514A">{escape(i["nota"])}</td></tr>' for i in items)
    return f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FAF8F5;padding:32px 0"><tr><td align="center">
<table role="presentation" width="640" cellpadding="0" cellspacing="0" style="max-width:640px;width:100%;background:#fff;border:1px solid #EBE3D7;font-family:Jost,Futura,Century Gothic,Arial,sans-serif">
<tr><td align="center" style="padding:28px 24px 8px"><img src="{logo_abs(settings)}" width="180" alt="{escape(settings['sender_name'])}" style="display:block;width:180px;height:auto;border:0"></td></tr>
<tr><td style="padding:24px 32px 8px"><p style="margin:0;font-size:11px;letter-spacing:3px;text-transform:uppercase;color:#B89758">Riepilogo follow-up · {_it(today_rome())}</p>
<h1 style="margin:10px 0 0;font-family:Jost,Futura,Century Gothic,Arial,sans-serif;font-weight:500;font-size:28px;color:#1A1816">Buongiorno {escape(name)}, oggi da contattare: {len(items)}</h1></td></tr>
<tr><td style="padding:16px 32px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="font-size:13px;color:#1A1816">
<tr style="font-size:10px;letter-spacing:2px;text-transform:uppercase;color:#8C7A5B"><td style="padding:6px 8px">Contatto</td><td style="padding:6px 8px">Tipo</td><td style="padding:6px 8px">Evento</td><td style="padding:6px 8px">Scadenza</td><td style="padding:6px 8px">Nota</td></tr>
{rows}</table></td></tr>
<tr><td align="center" style="padding:16px 32px 32px"><a href="{PUBLIC_APP_URL}/follow-up?cliente={settings.get('slug', '')}" style="display:inline-block;background:#1A1816;color:#FAF8F5;text-decoration:none;font-size:12px;letter-spacing:3px;text-transform:uppercase;padding:14px 28px">Apri i follow-up</a></td></tr>
{POWERED_BY}
</table></td></tr></table>"""


async def send_followup_digest() -> dict:
    """Idempotent per admin per day (digest_log _id = user:date)."""
    day = today_rome()
    items = await due_followups()
    settings = await get_settings()
    out = {"data": day, "follow_up": len(items), "inviati": 0, "gia_inviati": 0, "disattivati": 0, "nessun_follow_up": 0, "errori": 0, "dettagli": []}
    tid = (current_tenant() or {}).get("_id")
    admins = []
    for m in await raw_db.memberships.find({"tenant_id": str(tid), "role": "admin", "attivo": {"$ne": False}}).to_list(100):
        u = await raw_db.users.find_one({"_id": oid(m["user_id"]), "attivo": {"$ne": False}})
        if u:
            admins.append({**u, "digest_attivo": m.get("digest_attivo", u.get("digest_attivo")), "digest_email": m.get("digest_email", u.get("digest_email"))})
    for admin in admins:
        to = admin.get("digest_email") or admin["email"]
        if admin.get("digest_attivo") is False:
            out["disattivati"] += 1
            continue
        if not items:
            out["nessun_follow_up"] += 1
            continue
        key = f"{tid}:{admin['_id']}:{day}"
        try:
            await db.digest_log.insert_one({"_id": key, "user_id": str(admin["_id"]), "data": day, "at": now_iso(), "email": to, "follow_up": len(items)})
        except DuplicateKeyError:
            out["gia_inviati"] += 1
            continue
        try:
            await send_email(to=to, subject=f"Follow-up di oggi · {len(items)} da contattare", html=themed(digest_html(admin.get("name") or "", items, settings), settings),
                             from_name=settings["sender_name"], reply_to=settings.get("reply_to"))
            out["inviati"] += 1
            out["dettagli"].append({"email": to, "esito": "inviato"})
        except (EmailError, ValueError) as e:
            await db.digest_log.delete_one({"_id": key})
            out["errori"] += 1
            out["dettagli"].append({"email": to, "esito": "errore", "motivo": str(e)})
    parts = [f"{out['inviati']} riepiloghi inviati"] if out["inviati"] else []
    if out["gia_inviati"]:
        parts.append(f"{out['gia_inviati']} già inviati oggi: nessun nuovo invio")
    if out["disattivati"] and not out["inviati"]:
        parts.append(f"{out['disattivati']} amministratori con riepilogo disattivato")
    if not items:
        parts = ["Nessun follow-up in scadenza: nessuna email inviata"]
    if out["errori"]:
        parts.append(f"{out['errori']} in errore")
    out["message"] = ", ".join(parts) or "Nessuna email inviata"
    logger.info(f"Riepilogo follow-up: {out}")
    return out
