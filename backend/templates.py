from datetime import datetime, timedelta, timezone
from html import escape
from typing import Optional

from core import PUBLIC_APP_URL, TIPOLOGIE, current_tenant, fmt_rome, invite_link, public_base, tenant_slug
from settings_service import logo_abs

POWERED_BY = (f'<tr><td align="center" style="padding:0 40px 24px;font-family:Jost,Futura,Century Gothic,Arial,sans-serif;font-size:10px;letter-spacing:1px;color:#9A948C">'
              f'Powered by <a href="{PUBLIC_APP_URL}" style="color:#1B2A5E;text-decoration:none;font-weight:bold">Nouvelle Eventi</a></td></tr>')

DEFAULT_TESTI = {
    "whatsapp": "Gentile {nome}, Atelier Signore è lieto di invitarLa a «{evento}» il {data} presso {luogo}.\nConfermi la Sua presenza e riceva il Suo pass personale qui: {link}",
    "email_oggetto": "Invito personale · {evento}",
    "email_intestazione": "{evento}",
    "email_corpo": "Gentile {nome},\nsiamo lieti di invitarLa a vivere con noi questo momento esclusivo.",
    "email_condizioni": "Invito personale e non cedibile. La preghiamo di confermare la Sua presenza dalla pagina personale.",
    "landing": "Gentile {nome},\nsiamo lieti di invitarLa a vivere con noi questo momento esclusivo.",
    "whatsapp_promemoria": "Gentile {nome}, Le ricordiamo con piacere il Suo appuntamento con Atelier Signore: «{evento}» il {data} presso {luogo}.\nAll'ingresso presenti il QR della Sua pagina personale: {link}",
}
TESTI_KEYS = tuple(DEFAULT_TESTI)
PLACEHOLDERS = ("nome", "cognome", "evento", "data", "luogo", "sessione", "link", "codice")


def testi(event: dict) -> dict:
    custom = event.get("testi") or {}
    defaults = default_testi()
    return {k: (custom.get(k) or defaults[k]) for k in TESTI_KEYS}


def default_testi() -> dict:
    nome = (current_tenant() or {}).get("nome") or "Atelier Signore"
    return {k: v.replace("Atelier Signore", nome) for k, v in DEFAULT_TESTI.items()}


def session_of(event: dict, inv: dict) -> Optional[dict]:
    sid = inv.get("session_id")
    return next((s for s in event.get("sessioni") or [] if s["id"] == sid), None) if sid else None


def session_label(s: Optional[dict]) -> str:
    if not s:
        return ""
    return f"{s['nome']} · {fmt_rome(s['inizio'])}–{fmt_rome(s['fine'])[-5:]}"


def context(contact: dict, event: dict, inv: dict) -> dict:
    s = session_of(event, inv)
    luogo = ", ".join(x for x in (event.get("sede"), event.get("indirizzo")) if x)
    return {
        "nome": contact.get("nome", ""), "cognome": contact.get("cognome", ""), "evento": event.get("nome", ""),
        "data": fmt_rome(s["inizio"] if s else event.get("data_inizio")), "luogo": luogo,
        "sessione": session_label(s), "link": invite_link(inv["token"]), "codice": inv.get("alt_code", ""),
    }


def render(text: str, ctx: dict) -> str:
    for k, v in ctx.items():
        text = text.replace("{" + k + "}", v)
    return text


def whatsapp_text(contact: dict, event: dict, inv: dict, key: str = "whatsapp") -> str:
    tpl = testi(event)[key]
    ctx = context(contact, event, inv)
    text = render(tpl, ctx)
    if ctx["sessione"] and "{sessione}" not in tpl:
        text = text.replace("\n", f"\nSessione: {ctx['sessione']}.\n", 1)
    return text.replace(" \n", "\n").strip()


def landing_text(contact: dict, event: dict, inv: dict) -> str:
    return render(testi(event)["landing"], context(contact, event, inv))


def _when(event: dict, s: Optional[dict]) -> str:
    start, end = (s["inizio"], s["fine"]) if s else (event.get("data_inizio"), event.get("data_fine"))
    a, b = fmt_rome(start), fmt_rome(end)
    if not b:
        return a
    return f"{a} – {b[-5:]}" if a[:10] == b[:10] else f"{a} – {b}"


def _p(text: str) -> str:
    return escape(text).replace("\n", "<br>")


SERIF = "Jost,Futura,Century Gothic,Arial,sans-serif"


def build_email(kind: str, contact: dict, event: dict, inv: dict, settings: dict, extra: Optional[dict] = None, preview: bool = False) -> tuple[str, str]:
    """kind: invito | promemoria | posto_liberato."""
    extra = extra or {}
    ctx = context(contact, event, inv)
    t = testi(event)
    s = session_of(event, inv)
    token = inv["token"]
    slug = settings.get("slug") or "atelier-signore"
    click = f"{public_base()}/privacy" if preview else f"{PUBLIC_APP_URL}/api/t/{slug}/c/{token}?m={kind}"
    pixel_html = "" if preview else f'<img src="{PUBLIC_APP_URL}/api/t/{slug}/o/{token}.gif?m={kind}" width="1" height="1" alt="" style="display:block;border:0;width:1px;height:1px">'
    unsub = f"{public_base()}/privacy" if preview else f"{public_base()}/disiscrizione/{token}"
    qr = f"{PUBLIC_APP_URL}/api/public/invitations/{token}/qr.png"
    cover = f"{PUBLIC_APP_URL}/api/files/{event['cover_path']}" if event.get("cover_path") else None
    tip = TIPOLOGIE.get(event.get("tipologia"), ("Evento",))[0]
    if kind == "promemoria":
        subject = f"Promemoria · {event['nome']} è domani"
        eyebrow, heading = "Promemoria", event["nome"]
        body = f"Gentile {ctx['nome']},\nLe ricordiamo con piacere il Suo appuntamento di domani. Presenti il QR personale all'ingresso."
        cta, show_qr, conditions = "Apri il Suo invito", True, ""
    elif kind == "posto_liberato":
        subject = f"Si è liberato un posto · {event['nome']}"
        eyebrow, heading = "Lista d'attesa", "Si è liberato un posto"
        body = (f"Gentile {ctx['nome']},\nsi è liberato un posto per «{event['nome']}». Il posto è riservato per Lei fino al "
                f"{fmt_rome(extra.get('scadenza'))}: confermi dalla Sua pagina personale.")
        cta, show_qr, conditions = "Conferma il posto", False, ""
    else:
        subject = render(t["email_oggetto"], ctx)
        eyebrow, heading = f"{tip} · Invito personale", render(t["email_intestazione"], ctx)
        body = render(t["email_corpo"], ctx)
        cta, show_qr, conditions = "Apri il Suo invito", True, render(t["email_condizioni"], ctx)

    rows = [("Quando", _when(event, s)), ("Sessione", session_label(s)), ("Dove", event.get("sede", "")), ("Indirizzo", event.get("indirizzo", ""))]
    rows_html = "".join(
        f'<tr><td style="padding:6px 0;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#8C7A5B;width:110px;vertical-align:top">{k}</td>'
        f'<td style="padding:6px 0;font-size:15px;color:#1A1816">{escape(v)}</td></tr>' for k, v in rows if v)
    cover_html = (f'<tr><td><img src="{cover}" width="600" alt="{escape(event["nome"])}" style="display:block;width:100%;max-width:600px;height:auto;border:0"></td></tr>') if cover else ""
    qr_html = (f'<tr><td align="center" style="padding:28px 40px 8px;font-family:Jost,Futura,Century Gothic,Arial,sans-serif">'
               f'<img src="{qr}" width="180" height="180" alt="QR personale" style="display:block;border:1px solid #EBE3D7;padding:8px;background:#fff">'
               f'<p style="margin:12px 0 0;font-size:11px;letter-spacing:2px;text-transform:uppercase;color:#8C8379">Codice alternativo</p>'
               f'<p style="margin:4px 0 0;font-family:Jost,Futura,\'Century Gothic\',Arial,sans-serif;font-size:20px;letter-spacing:4px;color:#1A1816">{escape(inv["alt_code"])}</p></td></tr>') if show_qr else ""
    cond_html = (f'<tr><td style="padding:24px 40px 0;font-family:Jost,Futura,Century Gothic,Arial,sans-serif"><p style="margin:0;padding:14px 16px;background:#F9F5EC;border-left:2px solid #B89758;'
                 f'font-size:12px;line-height:1.6;color:#57514A">{_p(conditions)}</p></td></tr>') if conditions else ""
    contacts = " · ".join(x for x in (settings.get("atelier_telefono"), settings.get("atelier_email")) if x)
    html = f"""<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#FAF8F5;padding:32px 0">
<tr><td align="center">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%;background:#FFFFFF;border:1px solid #EBE3D7">
<tr><td align="center" style="padding:28px 24px 24px"><img src="{logo_abs(settings)}" width="200" alt="{escape(settings['sender_name'])}" style="display:block;width:200px;max-width:60%;height:auto;border:0"></td></tr>
{cover_html}
<tr><td style="padding:36px 40px 8px;font-family:Jost,Futura,Century Gothic,Arial,sans-serif">
<p style="margin:0;font-size:11px;letter-spacing:3px;text-transform:uppercase;color:#B89758">{escape(eyebrow)}</p>
<h1 style="margin:12px 0 0;font-family:{SERIF};font-weight:500;font-size:32px;line-height:1.2;color:#1A1816">{escape(heading)}</h1>
<p style="margin:20px 0 0;font-size:15px;line-height:1.7;color:#2C2926">{_p(body)}</p>
<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:24px;border-top:1px solid #EBE3D7;padding-top:12px;width:100%">{rows_html}</table>
</td></tr>
<tr><td align="center" style="padding:32px 40px 8px">
<a href="{click}" style="display:inline-block;background:#1A1816;color:#FAF8F5;text-decoration:none;font-family:Jost,Futura,Century Gothic,Arial,sans-serif;font-size:13px;letter-spacing:3px;text-transform:uppercase;padding:16px 32px">{cta}</a>
</td></tr>
{qr_html}
{cond_html}
<tr><td style="padding:32px 40px;font-family:Jost,Futura,Century Gothic,Arial,sans-serif;font-size:11px;color:#8C8379;line-height:1.7;border-top:1px solid #EBE3D7;margin-top:24px" align="center">
Inviato da {escape(settings['sender_name'])}{(' · ' + escape(contacts)) if contacts else ''}<br>
Non chiediamo mai dati di pagamento o password via email.<br>
<a href="{unsub}" style="color:#8C8379">Non desidera più ricevere comunicazioni? Annulli l'iscrizione</a>
{pixel_html}
</td></tr>
{POWERED_BY}
</table></td></tr></table>"""
    return subject, themed(html, settings)


def ics(contact: dict, event: dict, inv: dict) -> str:
    s = session_of(event, inv)
    start = s["inizio"] if s else event["data_inizio"]
    end = (s["fine"] if s else event.get("data_fine")) or (datetime.fromisoformat(start) + timedelta(hours=2)).isoformat()
    fmt = lambda iso: datetime.fromisoformat(iso).strftime("%Y%m%dT%H%M%SZ")  # noqa: E731
    esc = lambda v: v.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")  # noqa: E731
    desc = f"Invito personale: {invite_link(inv['token'])}\\nCodice: {inv['alt_code']}"
    if s:
        desc = f"Sessione: {esc(session_label(s))}\\n" + desc
    location = ", ".join(x for x in (event.get("sede"), event.get("indirizzo")) if x)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", f"PRODID:-//{tenant_slug() or 'nouvelle-eventi'}//Nouvelle Eventi//IT", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "BEGIN:VEVENT", f"UID:{inv['token']}@{tenant_slug() or 'nouvelle-eventi'}", f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
             f"DTSTART:{fmt(start)}", f"DTEND:{fmt(end)}", f"SUMMARY:{esc(event['nome'])}", f"LOCATION:{esc(location)}",
             f"DESCRIPTION:{desc}", f"URL:{invite_link(inv['token'])}", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(lines) + "\r\n"


def themed(html: str, settings: dict) -> str:
    return html.replace("#1A1816", settings.get("colore_primario") or "#1A1816").replace("#B89758", settings.get("colore_accento") or "#B89758")
