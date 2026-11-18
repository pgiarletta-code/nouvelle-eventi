from datetime import datetime, timedelta, timezone

from core import db, new_token, now_iso
from models import Anomaly, FollowUp, Invitation
from routes_checkin import legacy_accessi

SFI_POINTS = ["Ingresso principale", "Ingresso VIP"]


def _iso(dt: datetime) -> str:
    return dt.isoformat()


async def _inv(code: str) -> dict:
    return await db.invitations.find_one({"alt_code": code}) or {}


async def seed_phase3():
    if await db.meta.find_one({"_id": "seed_v3"}):
        return
    sfi = await db.events.find_one({"codice": "SFI-2027-01"})
    if sfi:
        sid = str(sfi["_id"])
        await db.events.update_one({"_id": sfi["_id"]}, {"$set": {"punti_accesso": SFI_POINTS, "checkout_attivo": True}})
        async for inv in db.invitations.find({"stato": "entrato", "$or": [{"accessi": {"$exists": False}}, {"accessi": []}]}):
            acc = legacy_accessi(inv)
            punto = SFI_POINTS[0] if inv["event_id"] == sid else None
            for a in acc:
                a["punto"] = a.get("punto") or punto
            await db.invitations.update_one({"_id": inv["_id"]}, {"$set": {"accessi": acc, "checkin_punto_accesso": punto}})
        op = await db.users.find_one({"email": "ingresso@ateliersignore.it"}) or await db.users.find_one({"role": "operatore"}) or {}
        op_name, op_id = op.get("name", "Operatore Ingresso"), str(op.get("_id", ""))
        now = datetime.now(timezone.utc)
        t1, t2, t3 = now - timedelta(hours=3), now - timedelta(hours=2), now - timedelta(minutes=90)
        base = {"operatore": op_name, "operatore_id": op_id, "fuori_lista": False}
        chiara = await _inv("ENTR2027")
        if chiara:
            accessi = [{**base, "ingresso_at": _iso(t1), "uscita_at": _iso(t2), "uscita_operatore": op_name, "punto": "Ingresso VIP",
                        "tipo": "primo_accesso", "fuori_fascia": True, "autorizzato_manualmente": True},
                       {**base, "ingresso_at": _iso(t3), "uscita_at": None, "punto": "Ingresso principale", "tipo": "accesso_ripetuto",
                        "fuori_fascia": False, "autorizzato_manualmente": False}]
            await db.invitations.update_one({"_id": chiara["_id"]}, {"$set": {
                "entrato_at": _iso(t1), "uscito_at": None, "accesso_ripetuto": True, "checkin_punto_accesso": "Ingresso principale",
                "checkin_fuori_fascia": True, "checkin_autorizzato_manualmente": True, "accessi": accessi,
                "note_checkin": [{"testo": "Arrivata con la madre, accompagnata in prima fila.", "at": _iso(t1 + timedelta(minutes=5)), "operatore": op_name}]}})
            await db.anomalies.insert_one(Anomaly(event_id=sid, invitation_id=str(chiara["_id"]), tipo="qr_illeggibile",
                                                  testo="QR non leggibile dallo schermo incrinato: verificato con codice alternativo.",
                                                  ospite="Chiara De Luca", operatore=op_name, operatore_id=op_id, at=_iso(t1)).to_mongo())
        alessia = await db.contacts.find_one({"nome": "Alessia", "cognome": "Greco"})
        if alessia and not await db.invitations.find_one({"event_id": sid, "contact_id": str(alessia["_id"])}):
            at = _iso(now - timedelta(hours=1))
            await db.invitations.insert_one(Invitation(
                event_id=sid, contact_id=str(alessia["_id"]), token=new_token(), alt_code="FUOR2027", stato="entrato", fuori_lista=True,
                accompagnatori=1, entrato_at=at, checkin_operatore="Accoglienza Atelier", checkin_metodo="fuori_lista",
                checkin_punto_accesso="Ingresso principale",
                note_checkin=[{"testo": "Accompagnatrice della sposa Sara Ferrara, non in lista.", "at": at, "operatore": "Accoglienza Atelier"}],
                accessi=[{"ingresso_at": at, "uscita_at": None, "punto": "Ingresso principale", "operatore": "Accoglienza Atelier",
                          "operatore_id": "", "tipo": "primo_accesso", "fuori_fascia": False, "autorizzato_manualmente": False,
                          "fuori_lista": True}]).to_mongo())
        ilaria = await db.contacts.find_one({"nome": "Ilaria", "cognome": "Gallo"})
        if ilaria and not await db.invitations.find_one({"event_id": sid, "contact_id": str(ilaria["_id"])}):
            sent = _iso(now - timedelta(days=3))
            await db.invitations.insert_one(Invitation(
                event_id=sid, contact_id=str(ilaria["_id"]), token=new_token(), alt_code="BLOC2027", stato="inviato", canale="email",
                data_invio=sent, stato_invio="inviato", bloccato=True, bloccato_at=_iso(now - timedelta(days=1)),
                bloccato_motivo="Accesso revocato dalla direzione.",
                invii=[{"canale": "email", "tipo": "invito", "at": sent, "esito": "inviato", "motivo": None, "message_id": None}]).to_mongo())
    trk = await db.events.find_one({"codice": "TRK-2026-01"})
    if trk:
        tid = str(trk["_id"])
        manc, giulia = await _inv("MANC2026"), await _inv("TRNK2026")
        docs = []
        if manc:
            docs.append(FollowUp(contact_id=manc["contact_id"], event_id=tid, tipo="chiamata", stato="da_contattare", origine="segmento:mancata_partecipazione",
                                 nota="Non è venuta al Trunk Show: richiamare per fissare una prova abito.", creato_da="Amministrazione Atelier"))
        if giulia:
            docs.append(FollowUp(contact_id=giulia["contact_id"], event_id=tid, tipo="appuntamento", stato="fatto", data="2026-09-12",
                                 esito="Prova fissata, interessata al modello «Aurora».", nota="Dopo il Trunk Show.",
                                 creato_da="Amministrazione Atelier", fatto_at=now_iso()))
        if docs:
            await db.followups.insert_many([d.to_mongo() for d in docs])
    await db.meta.insert_one({"_id": "seed_v3", "at": now_iso()})
