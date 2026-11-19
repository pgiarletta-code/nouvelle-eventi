import io
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from pydantic import BaseModel

from channels import CHANNELS
from core import EVENT_STATI, FONTI, ROME, db, fmt_rome, now_iso, oid, require_admin
from models import FollowUp
from routes_checkin import ANOMALIE, checkin_stats, legacy_accessi
from routes_followups import TIPI
from templates import session_label, session_of

router = APIRouter(prefix="/events", tags=["report"], dependencies=[Depends(require_admin)])
CANALI = {"email": "Email", "whatsapp": "WhatsApp"}
STATI_INVITO = {"da_inviare": "Da inviare", "inviato": "Inviato", "errore": "Errore", "confermato": "Confermato",
                "annullato": "Annullato", "entrato": "Entrato", "in_attesa": "In lista d'attesa"}
SEGMENTI = {"invitati": "Invitati", "confermati": "Confermati", "entrati": "Entrati", "mancata_partecipazione": "Mancata partecipazione",
            "annullati": "Annullati", "in_attesa": "In lista d'attesa", "fuori_lista": "Fuori lista", "non_confermati": "Senza risposta"}
DIMENSIONI = {"sede": "Sede", "sessione": "Sessione", "canale": "Canale", "fonte": "Fonte"}


def in_segment(inv: dict, seg: str) -> bool:
    s, fl = inv["stato"], bool(inv.get("fuori_lista"))
    return {"invitati": not fl, "confermati": s in ("confermato", "entrato") and not fl, "entrati": s == "entrato",
            "mancata_partecipazione": s == "confermato", "annullati": s == "annullato", "in_attesa": s == "in_attesa",
            "fuori_lista": fl, "non_confermati": s in ("da_inviare", "inviato", "errore")}[seg]


def _sent(inv: dict, canale: str) -> bool:
    return any(x.get("canale") == canale and x.get("tipo", "invito") == "invito" and x.get("esito") == "inviato" for x in inv.get("invii") or [])


def _tracked(inv: dict, tipo: str) -> bool:
    return any(t.get("tipo") == tipo for t in inv.get("tracking") or [])


def _pct(a: int, b: int) -> float:
    return round(a / b * 100, 1) if b else 0.0


def _row(invs: list[dict]) -> dict:
    conf = sum(in_segment(i, "confermati") for i in invs)
    entrati_lista = sum(1 for i in invs if i["stato"] == "entrato" and not i.get("fuori_lista"))
    return {"invitati": sum(in_segment(i, "invitati") for i in invs), "confermati": conf,
            "entrati": sum(in_segment(i, "entrati") for i in invs), "mancata_partecipazione": sum(in_segment(i, "mancata_partecipazione") for i in invs),
            "fuori_lista": sum(in_segment(i, "fuori_lista") for i in invs), "tasso_partecipazione": _pct(entrati_lista, conf)}


async def load_event_data(event_id: str) -> tuple[dict, list[dict], dict]:
    ev = await db.events.find_one({"_id": oid(event_id)})
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    invs = await db.invitations.find({"event_id": event_id}).sort("created_at", 1).to_list(10000)
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(i["contact_id"]) for i in invs]}}).to_list(10000)}
    return ev, invs, contacts


def _keys(ev: dict, inv: dict, c: dict) -> dict:
    sessions = {s["id"]: s["nome"] for s in ev.get("sessioni") or []}
    return {"sede": c.get("sede") or "Non indicata", "sessione": sessions.get(inv.get("session_id") or "", "Nessuna sessione"),
            "canale": CANALI.get(inv.get("canale") or "", "Non inviato"), "fonte": FONTI.get(c.get("fonte") or "", "Non indicata")}


def build_report(ev: dict, invs: list[dict], contacts: dict) -> dict:
    base = _row(invs)
    counters = {**base, "inviati_email": sum(_sent(i, "email") for i in invs), "inviati_whatsapp": sum(_sent(i, "whatsapp") for i in invs),
                "aperture_email": sum(_tracked(i, "apertura") for i in invs), "click_email": sum(_tracked(i, "click") for i in invs),
                "annullati": sum(in_segment(i, "annullati") for i in invs), "in_attesa": sum(in_segment(i, "in_attesa") for i in invs),
                "presenti": sum(1 for i in invs if i["stato"] == "entrato" and not i.get("uscito_at"))}
    groups: dict = {d: defaultdict(list) for d in DIMENSIONI}
    for inv in invs:
        for dim, key in _keys(ev, inv, contacts.get(inv["contact_id"], {})).items():
            groups[dim][key].append(inv)
    breakdown = {d: sorted(({"chiave": k, **_row(v)} for k, v in g.items()), key=lambda r: (-r["invitati"], r["chiave"])) for d, g in groups.items()}
    segmenti = {k: {"label": v, "count": sum(in_segment(i, k) for i in invs)} for k, v in SEGMENTI.items()}
    return {"counters": counters, "breakdown": breakdown, "segmenti": segmenti, "dimensioni": DIMENSIONI}


@router.get("/{event_id}/report")
async def event_report(event_id: str):
    ev, invs, contacts = await load_event_data(event_id)
    return {"evento": {"id": event_id, "nome": ev["nome"], "stato_label": EVENT_STATI.get(ev["stato"])}, **build_report(ev, invs, contacts)}


class SegmentoIn(BaseModel):
    segmento: str
    tipo: str = "chiamata"
    nota: str = ""


@router.post("/{event_id}/followup")
async def followup_from_segment(event_id: str, body: SegmentoIn, user: dict = Depends(require_admin)):
    if body.segmento not in SEGMENTI:
        raise HTTPException(status_code=422, detail="Segmento non valido")
    if body.tipo not in TIPI:
        raise HTTPException(status_code=422, detail="Tipo di attività non valido")
    _, invs, _ = await load_event_data(event_id)
    pending = {d["contact_id"] for d in await db.followups.find({"event_id": event_id, "stato": "da_contattare"}, {"contact_id": 1}).to_list(10000)}
    created, skipped = [], 0
    for inv in invs:
        if not in_segment(inv, body.segmento):
            continue
        if inv["contact_id"] in pending:
            skipped += 1
            continue
        pending.add(inv["contact_id"])
        created.append(FollowUp(contact_id=inv["contact_id"], event_id=event_id, tipo=body.tipo, stato="da_contattare",
                                nota=body.nota.strip() or f"Da segmento «{SEGMENTI[body.segmento]}»", origine=f"segmento:{body.segmento}",
                                creato_da=user["name"] or user["email"]).to_mongo())
    if created:
        await db.followups.insert_many(created)
    msg = f"Creati {len(created)} follow-up" + (f", {skipped} già presenti" if skipped else "")
    return {"creati": len(created), "saltati": skipped, "message": msg}


class AccessoIn(BaseModel):
    punti_accesso: list[str] = []
    checkout_attivo: bool = False


@router.put("/{event_id}/accesso")
async def set_access(event_id: str, body: AccessoIn):
    punti = list(dict.fromkeys(p.strip()[:60] for p in body.punti_accesso if p.strip()))
    if len(punti) > 20:
        raise HTTPException(status_code=422, detail="Massimo 20 punti di accesso")
    doc = await db.events.find_one_and_update({"_id": oid(event_id)}, {"$set": {"punti_accesso": punti, "checkout_attivo": body.checkout_attivo}},
                                              return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    return {"punti_accesso": punti, "checkout_attivo": body.checkout_attivo}


@router.get("/{event_id}/anomalie")
async def list_anomalies(event_id: str):
    docs = await db.anomalies.find({"event_id": event_id}).sort("at", -1).to_list(1000)
    return [{"id": str(d["_id"]), "tipo": d["tipo"], "tipo_label": ANOMALIE.get(d["tipo"], d["tipo"]), "testo": d.get("testo", ""),
             "ospite": d.get("ospite", ""), "invitation_id": d.get("invitation_id"), "operatore": d["operatore"], "at": d["at"]} for d in docs]


def _short(c: dict) -> str:
    cog = (c.get("cognome") or "").strip()
    return f"{c.get('nome', '')} {cog[:1]}.".strip() if cog else c.get("nome", "")


@router.get("/{event_id}/live")
async def live(event_id: str):
    ev = await db.events.find_one({"_id": oid(event_id)})
    if not ev:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    invs = await db.invitations.find({"event_id": event_id, "stato": {"$in": ["confermato", "entrato"]}},
                                     {"contact_id": 1, "stato": 1, "session_id": 1, "uscito_at": 1, "accessi": 1, "entrato_at": 1,
                                      "checkin_punto_accesso": 1, "accompagnatori": 1, "fuori_lista": 1}).to_list(10000)
    sessions = ev.get("sessioni") or []
    per_session = []
    for s in sessions:
        mine = [i for i in invs if i.get("session_id") == s["id"]]
        per_session.append({"id": s["id"], "nome": s["nome"], "inizio": s["inizio"], "fine": s["fine"],
                            "confermati": len(mine), "entrati": sum(i["stato"] == "entrato" for i in mine),
                            "presenti": sum(i["stato"] == "entrato" and not i.get("uscito_at") for i in mine)})
    names = {s["id"]: s["nome"] for s in sessions}
    arrivals = [(a, i) for i in invs if i["stato"] == "entrato" for a in legacy_accessi(i)]
    arrivals.sort(key=lambda x: x[0]["ingresso_at"], reverse=True)
    arrivals = arrivals[:10]
    contacts = {str(c["_id"]): c for c in await db.contacts.find({"_id": {"$in": [oid(i["contact_id"]) for _, i in arrivals]}},
                                                                 {"nome": 1, "cognome": 1}).to_list(10)}
    ultimi = [{"nome": _short(contacts.get(i["contact_id"], {})), "ora": a["ingresso_at"], "sessione": names.get(i.get("session_id") or ""),
               "punto": a.get("punto"), "accompagnatori": i.get("accompagnatori", 0), "ripetuto": a.get("tipo") == "accesso_ripetuto",
               "fuori_lista": bool(i.get("fuori_lista"))} for a, i in arrivals]
    return {"evento": {"nome": ev["nome"], "sede": ev.get("sede", ""), "data_inizio": ev.get("data_inizio"), "stato_label": EVENT_STATI.get(ev["stato"])},
            **await checkin_stats(event_id), "sessioni": per_session, "ultimi_arrivi": ultimi, "aggiornato_at": now_iso()}


def _flags(a: dict) -> str:
    out = ["Accesso ripetuto" if a.get("tipo") == "accesso_ripetuto" else "Primo accesso"]
    out += [label for key, label in (("fuori_fascia", "Fuori fascia"), ("autorizzato_manualmente", "Autorizzato manualmente"),
                                     ("fuori_lista", "Fuori lista")) if a.get(key)]
    return ", ".join(out)


def _sheet(wb: Workbook, title: str, headers: list[str], rows: list[list], first: bool = False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(headers)
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1A1816")
        cell.alignment = Alignment(vertical="center")
    for r in rows:
        ws.append(r)
    for i, h in enumerate(headers, start=1):
        width = max([len(str(h))] + [len(str(r[i - 1])) for r in rows if len(r) >= i and r[i - 1] is not None]) + 2
        ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = min(width, 50)
    ws.freeze_panes = "A2"
    return ws


COUNTER_LABELS = [("invitati", "Invitati"), ("inviati_email", "Inviti inviati via email"), ("inviati_whatsapp", "Inviti inviati via WhatsApp"),
                  ("aperture_email", "Email aperte"), ("click_email", "Click email"), ("confermati", "Confermati"), ("annullati", "Annullati"),
                  ("in_attesa", "In lista d'attesa"), ("entrati", "Entrati"), ("mancata_partecipazione", "Mancata partecipazione"),
                  ("fuori_lista", "Fuori lista"), ("presenti", "Presenti in sala"), ("tasso_partecipazione", "Tasso di partecipazione (%)")]


def build_workbook(ev: dict, invs: list[dict], contacts: dict) -> bytes:
    wb = Workbook()
    sessions = {s["id"]: s["nome"] for s in ev.get("sessioni") or []}
    rows_inv, pres = [], []
    for inv in invs:
        c = contacts.get(inv["contact_id"], {})
        rows_inv.append([c.get("nome", ""), c.get("cognome", ""), c.get("email") or "", c.get("telefono") or "", c.get("sede", ""),
                         sessions.get(inv.get("session_id") or "", ""), CANALI.get(inv.get("canale") or "", ""), fmt_rome(inv.get("data_invio")),
                         STATI_INVITO.get(inv["stato"], inv["stato"]), inv.get("accompagnatori", 0), inv["alt_code"],
                         "Sì" if inv.get("fuori_lista") else "No", "Sì" if inv.get("bloccato") else "No"])
        for a in legacy_accessi(inv):
            pres.append((a.get("ingresso_at") or "", [c.get("nome", ""), c.get("cognome", ""), fmt_rome(a.get("ingresso_at")), fmt_rome(a.get("uscita_at")),
                                                      a.get("punto") or "", a.get("operatore") or "", _flags(a)]))
    rows_pres = [r for _, r in sorted(pres, key=lambda x: x[0])]
    _sheet(wb, "Invitati", ["Nome", "Cognome", "Email", "Telefono", "Sede", "Sessione", "Canale", "Data invio", "Stato", "Accompagnatori",
                            "Codice", "Fuori lista", "Bloccato"], rows_inv, first=True)
    _sheet(wb, "Presenze", ["Nome", "Cognome", "Ingresso", "Uscita", "Punto di accesso", "Operatore", "Flag"], rows_pres)
    rep = build_report(ev, invs, contacts)
    summary = [["Evento", ev["nome"]], ["Codice", ev["codice"]], ["Data", fmt_rome(ev.get("data_inizio"))], ["Stato", EVENT_STATI.get(ev["stato"])],
               ["Esportato il", fmt_rome(now_iso())], [""]]
    summary += [[label, rep["counters"][key]] for key, label in COUNTER_LABELS]
    for dim, label in DIMENSIONI.items():
        summary += [[""], [f"Per {label.lower()}", "Invitati", "Confermati", "Entrati", "Mancata partecipazione", "Fuori lista", "Partecipazione (%)"]]
        summary += [[r["chiave"], r["invitati"], r["confermati"], r["entrati"], r["mancata_partecipazione"], r["fuori_lista"], r["tasso_partecipazione"]]
                    for r in rep["breakdown"][dim]]
    ws = _sheet(wb, "Riepilogo", ["Voce", "Valore"], summary)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, float):
                cell.number_format = "0.0"
    for row in ws.iter_rows(min_row=2):
        if row[0].value and str(row[0].value).startswith("Per "):
            for cell in row:
                cell.font = Font(bold=True)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


@router.get("/{event_id}/export.xlsx")
async def export_xlsx(event_id: str, sheet: Optional[str] = None):
    ev, invs, contacts = await load_event_data(event_id)
    data = build_workbook(ev, invs, contacts)
    filename = f"{ev['codice']}-report.xlsx"
    return StreamingResponse(io.BytesIO(data), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": f'attachment; filename="{filename}"'})


class IscrizioneIn(BaseModel):
    attiva: bool


@router.put("/{event_id}/iscrizione")
async def set_registration(event_id: str, body: IscrizioneIn):
    doc = await db.events.find_one_and_update({"_id": oid(event_id)}, {"$set": {"iscrizione_pubblica": body.attiva}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    count = await db.invitations.count_documents({"event_id": event_id, "origine": "modulo_pubblico"})
    return {"iscrizione_pubblica": body.attiva, "codice": doc["codice"], "iscritti_modulo": count}


@router.get("/{event_id}/iscrizione")
async def get_registration(event_id: str):
    doc = await db.events.find_one({"_id": oid(event_id)}, {"codice": 1, "iscrizione_pubblica": 1})
    if not doc:
        raise HTTPException(status_code=404, detail="Evento non trovato")
    count = await db.invitations.count_documents({"event_id": event_id, "origine": "modulo_pubblico"})
    return {"iscrizione_pubblica": bool(doc.get("iscrizione_pubblica")), "codice": doc["codice"], "iscritti_modulo": count}


def _needs_wa_reminder(inv: dict, c: dict) -> bool:
    if not c.get("telefono_norm"):
        return False
    if not c.get("email"):
        return True
    mails = [x for x in inv.get("invii") or [] if x.get("tipo") == "promemoria" and x.get("canale") == "email"]
    return bool(mails) and mails[-1].get("esito") == "errore" and not inv.get("promemoria_inviato_at")


@router.get("/{event_id}/promemoria-whatsapp")
async def whatsapp_reminders(event_id: str):
    ev, invs, contacts = await load_event_data(event_id)
    out = []
    for inv in invs:
        c = contacts.get(inv["contact_id"], {})
        if inv["stato"] != "confermato" or not _needs_wa_reminder(inv, c):
            continue
        s = session_of(ev, inv)
        out.append({"id": str(inv["_id"]), "nome": c.get("nome", ""), "cognome": c.get("cognome", ""), "telefono": c.get("telefono"),
                    "contact_id": inv["contact_id"], "alt_code": inv["alt_code"], "sessione": session_label(s) or None,
                    "motivo": "Email mancante" if not c.get("email") else "Promemoria email non riuscito",
                    "wa_link": CHANNELS["whatsapp"].link(c, ev, inv, "whatsapp_promemoria"), "promemoria_whatsapp_at": inv.get("promemoria_whatsapp_at")})
    return out


@router.post("/{event_id}/promemoria-whatsapp/{invitation_id}")
async def mark_whatsapp_reminder(event_id: str, invitation_id: str):
    now = now_iso()
    entry = {"canale": "whatsapp", "tipo": "promemoria", "at": now, "esito": "inviato", "motivo": None, "message_id": None}
    doc = await db.invitations.find_one_and_update({"_id": oid(invitation_id), "event_id": event_id},
                                                   {"$set": {"promemoria_whatsapp_at": now}, "$push": {"invii": entry}}, return_document=True)
    if not doc:
        raise HTTPException(status_code=404, detail="Invito non trovato")
    return {"promemoria_whatsapp_at": now, "message": "Promemoria WhatsApp segnato come inviato"}


confronto_router = APIRouter(prefix="/confronto", tags=["report"], dependencies=[Depends(require_admin)])
CONFRONTO_COLS = [("invitati", "Invitati"), ("confermati", "Confermati"), ("entrati", "Entrati"),
                  ("mancata_partecipazione", "Mancata partecipazione"), ("tasso_partecipazione", "Tasso partecipazione (%)")]


async def build_comparison(ids: str, da: str, a: str) -> dict:
    query: dict = {}
    if ids:
        query["_id"] = {"$in": [oid(i) for i in ids.split(",") if i.strip()]}
    rng = {}
    try:
        if da:
            rng["$gte"] = datetime.fromisoformat(da).replace(tzinfo=ROME).astimezone(timezone.utc).isoformat()
        if a:
            rng["$lt"] = (datetime.fromisoformat(a).replace(tzinfo=ROME) + timedelta(days=1)).astimezone(timezone.utc).isoformat()
    except ValueError:
        raise HTTPException(status_code=422, detail="Data non valida")
    if not ids and rng:
        query["data_inizio"] = rng
    events = await db.events.find(query).sort("data_inizio", 1).to_list(50) if query else []
    if len(events) < 2:
        raise HTTPException(status_code=422, detail="Seleziona almeno due eventi")
    out = []
    for ev in events:
        _, invs, contacts = await load_event_data(str(ev["_id"]))
        rep = build_report(ev, invs, contacts)
        out.append({"id": str(ev["_id"]), "nome": ev["nome"], "codice": ev["codice"], "data_inizio": ev.get("data_inizio"), "sede": ev.get("sede", ""),
                    "stato_label": EVENT_STATI.get(ev["stato"]), "counters": rep["counters"],
                    "breakdown": {"canale": rep["breakdown"]["canale"], "sede": rep["breakdown"]["sede"]}})
    keys = {d: sorted({r["chiave"] for e in out for r in e["breakdown"][d]}) for d in ("canale", "sede")}
    return {"eventi": out, "colonne": dict(CONFRONTO_COLS), "chiavi": keys}


@confronto_router.get("")
async def compare(ids: str = "", da: str = "", a: str = ""):
    return await build_comparison(ids, da, a)


@confronto_router.get("/export.xlsx")
async def compare_xlsx(ids: str = "", da: str = "", a: str = ""):
    data = await build_comparison(ids, da, a)
    wb = Workbook()
    evs = data["eventi"]
    head = ["Voce"] + [f"{e['nome']} ({fmt_rome(e['data_inizio'], with_time=False)})" for e in evs]
    rows = [[label] + [e["counters"][k] for e in evs] for k, label in CONFRONTO_COLS]
    for dim, label in (("canale", "Canale"), ("sede", "Sede")):
        for key in data["chiavi"][dim]:
            for metric, mlabel in (("invitati", "invitati"), ("entrati", "entrati"), ("mancata_partecipazione", "mancata part."), ("tasso_partecipazione", "part. %")):
                vals = [next((r[metric] for r in e["breakdown"][dim] if r["chiave"] == key), 0) for e in evs]
                rows.append([f"{label} {key} · {mlabel}"] + vals)
    ws = _sheet(wb, "Confronto", head, rows, first=True)
    for row in ws.iter_rows(min_row=2):
        for cell in row:
            if isinstance(cell.value, float):
                cell.number_format = "0.0"
    buf = io.BytesIO()
    wb.save(buf)
    return StreamingResponse(io.BytesIO(buf.getvalue()), media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             headers={"Content-Disposition": 'attachment; filename="confronto-eventi.xlsx"'})
