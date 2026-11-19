from typing import Optional

from pydantic import BaseModel, Field

from core import BaseDocument, PyObjectId, now_iso


class Contact(BaseDocument):
    nome: str = ""
    cognome: str = ""
    email: Optional[str] = None
    telefono: Optional[str] = None
    telefono_norm: Optional[str] = None
    tipo: str = "lead"
    fonte: str = "manuale"
    sede: str = ""
    data_nozze: Optional[str] = None
    consenso_whatsapp: bool = False
    consenso_newsletter: bool = False
    note: str = ""
    provincia: str = ""
    regione: str = ""
    campagna_meta: str = ""
    collezione_interesse: str = ""
    appuntamento_effettuato: bool = False
    data_appuntamento: Optional[str] = None
    fascia_valore: str = ""
    data_acquisizione: Optional[str] = None
    modifiche: list[dict] = Field(default_factory=list)
    external_crm_id: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)
    updated_at: str = Field(default_factory=now_iso)


class Event(BaseDocument):
    nome: str
    codice: str
    tipologia: str = "sfilata"
    descrizione: str = ""
    sede: str
    indirizzo: str = ""
    data_inizio: str
    data_fine: Optional[str] = None
    max_partecipanti: Optional[int] = None
    cover_path: Optional[str] = None
    istruzioni: str = ""
    contatti_organizzativi: str = ""
    link_mappa: str = ""
    note_riservate: str = ""
    stato: str = "in_preparazione"
    sessioni: list[dict] = Field(default_factory=list)
    testi: dict = Field(default_factory=dict)
    promemoria_attivo: bool = True
    punti_accesso: list[str] = Field(default_factory=list)
    checkout_attivo: bool = False
    iscrizione_pubblica: bool = False
    created_at: str = Field(default_factory=now_iso)


class Invitation(BaseDocument):
    event_id: PyObjectId
    contact_id: PyObjectId
    token: str
    alt_code: str
    stato: str = "da_inviare"
    accompagnatori: int = 0
    session_id: Optional[str] = None
    canale_preferito: Optional[str] = None
    canale: Optional[str] = None
    data_invio: Optional[str] = None
    stato_invio: Optional[str] = None
    errore_motivo: Optional[str] = None
    invii: list[dict] = Field(default_factory=list)
    tracking: list[dict] = Field(default_factory=list)
    confermato_at: Optional[str] = None
    annullato_at: Optional[str] = None
    annullato_motivo: Optional[str] = None
    attesa_dal: Optional[str] = None
    offerta_scadenza: Optional[str] = None
    offerta_inviata_at: Optional[str] = None
    promemoria_inviato_at: Optional[str] = None
    richieste_assistenza: list[dict] = Field(default_factory=list)
    entrato_at: Optional[str] = None
    checkin_operatore: Optional[str] = None
    checkin_operatore_id: Optional[str] = None
    checkin_user_agent: Optional[str] = None
    checkin_metodo: Optional[str] = None
    checkin_fuori_fascia: bool = False
    checkin_autorizzato_manualmente: bool = False
    tentativi_ripetuti: int = 0
    note_operatore: str = ""
    checkin_punto_accesso: Optional[str] = None
    uscito_at: Optional[str] = None
    accesso_ripetuto: bool = False
    accessi: list[dict] = Field(default_factory=list)
    note_checkin: list[dict] = Field(default_factory=list)
    fuori_lista: bool = False
    bloccato: bool = False
    bloccato_at: Optional[str] = None
    bloccato_motivo: str = ""
    promemoria_whatsapp_at: Optional[str] = None
    origine: str = "admin"
    utm: dict = Field(default_factory=dict)
    created_at: str = Field(default_factory=now_iso)


class CheckinLog(BaseDocument):
    event_id: str
    invitation_id: Optional[str] = None
    contact_id: Optional[str] = None
    esito: str
    valore: str = ""
    metodo: str
    operatore: str
    operatore_id: str
    user_agent: str = ""
    fuori_fascia: bool = False
    autorizzato_manualmente: bool = False
    modalita: str = "ingresso"
    punto_accesso: Optional[str] = None
    accesso_ripetuto: bool = False
    at: str = Field(default_factory=now_iso)


class Anomaly(BaseDocument):
    event_id: str
    invitation_id: Optional[str] = None
    tipo: str
    testo: str = ""
    ospite: str = ""
    operatore: str
    operatore_id: str
    at: str = Field(default_factory=now_iso)


class FollowUp(BaseDocument):
    contact_id: str
    event_id: Optional[str] = None
    tipo: str = "chiamata"
    data: Optional[str] = None
    data_scadenza: Optional[str] = None
    esito: str = ""
    nota: str = ""
    stato: str = "da_contattare"
    origine: str = "manuale"
    creato_da: str = ""
    fatto_at: Optional[str] = None
    created_at: str = Field(default_factory=now_iso)


class Cluster(BaseDocument):
    nome: str
    filtri: dict = Field(default_factory=dict)
    created_at: str = Field(default_factory=now_iso)


class ContactIn(BaseModel):
    nome: str = ""
    cognome: str = ""
    email: Optional[str] = None
    telefono: Optional[str] = None
    tipo: str = "lead"
    fonte: str = "manuale"
    sede: str = ""
    data_nozze: Optional[str] = None
    consenso_whatsapp: bool = False
    consenso_newsletter: bool = False
    note: str = ""
    provincia: str = ""
    regione: str = ""
    campagna_meta: str = ""
    collezione_interesse: str = ""
    appuntamento_effettuato: bool = False
    data_appuntamento: Optional[str] = None
    fascia_valore: str = ""
    data_acquisizione: Optional[str] = None
    external_crm_id: Optional[str] = None


class EventIn(BaseModel):
    nome: Optional[str] = None
    codice: Optional[str] = None
    tipologia: str = "sfilata"
    descrizione: str = ""
    sede: Optional[str] = None
    indirizzo: str = ""
    data_inizio: Optional[str] = None
    data_fine: Optional[str] = None
    max_partecipanti: Optional[int] = None
    istruzioni: str = ""
    contatti_organizzativi: str = ""
    link_mappa: str = ""
    note_riservate: str = ""
    stato: str = "in_preparazione"


class SessionIn(BaseModel):
    nome: str = ""
    data: Optional[str] = None
    ora_inizio: Optional[str] = None
    ora_fine: Optional[str] = None
    capienza: Optional[int] = None
