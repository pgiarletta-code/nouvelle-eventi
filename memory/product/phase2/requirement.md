# Phase 2 – Inviti avanzati (phase-2)

Goal: richer invitations — time sessions, advanced audience filters with pre-send checks, channel-specific invitation design with official Atelier Signore branding, landing page extras, email tracking, automatic reminder, waiting list. Builds on Phase 1 (all Phase 1 journeys stay valid). See ../overview.md F-12…F-16, F-22…F-24. UI in Italian.

## Functional requirements
Branding (F-24)
- REQ-44 [always] The system shall use the official Atelier Signore logo and collection imagery taken from https://www.ateliersignore.it (e.g. /l-atelier/) in the admin header, login, landing page and emails (interpreted).
- REQ-45 [event] When the admin uploads a logo/brand image in "Impostazioni", the system shall use it in invitations instead of the default.

Sessions (F-12)
- REQ-46 [event] When the admin adds a session (nome, data, ora inizio, ora fine, capienza) to an event, the system shall list it on the event.
- REQ-47 [unwanted] If a session ends before it starts or falls outside the event dates, then the system shall block save with a field error.
- REQ-48 [optional] Where an event has sessions, the landing page shall require the invitee to choose a session before confirming.
- REQ-49 [unwanted] If the chosen session is full, then the system shall show "Sessione al completo" and offer the waiting list.
- REQ-50 [event] When an invitee with a session is checked in during another session's time, the system shall show amber "Sessione errata" with the booked session and an "Autorizza comunque" button.
- REQ-51 [event] When the operator presses "Autorizza comunque", the system shall record the check-in flagged "accesso manualmente autorizzato".
- REQ-52 [event] When a check-in occurs outside the booked session time window (±30 min), the system shall flag it "fuori fascia" (interpreted).

Contact fields & advanced filters (F-13)
- REQ-53 [always] Contacts shall also store: provincia, regione, campagna Meta, collezione di interesse, appuntamento effettuato (sì/no + data), fascia di valore (bassa/media/alta/premium), data acquisizione lead. CSV/xlsx import accepts these columns.
- REQ-54 [always] The invitee selector shall filter by: data nozze entro una data, lead acquisiti negli ultimi 30/60/90 giorni, campagna Meta, collezione di interesse, provincia, regione, sede, appuntamento effettuato, lead senza appuntamento, partecipanti a un precedente evento, consenso WhatsApp, consenso newsletter, fascia di valore, selezione manuale.
- REQ-55 [event] When the admin saves a filter set as a "Cluster" with a name, the system shall make it reusable on any event.
- REQ-56 [always] Before adding invitees the system shall show: totale destinatari, duplicati (same email or phone), già invitati, senza consenso per il canale scelto.
- REQ-57 [event] When the admin ticks "Escludi senza consenso", the system shall drop contacts lacking the consent for the chosen channel.
- REQ-58 [always] The admin shall be able to add or remove single names from the preview list before confirming.
- REQ-59 [event] When the admin assigns invitees by sede, session or channel, the system shall store the assigned session and preferred channel on each invitation.

Invitation design (F-14)
- REQ-60 [event] When the admin edits the event "Invito" tab, the system shall store separate texts for WhatsApp message, email (oggetto, intestazione, corpo, condizioni di partecipazione) and landing page.
- REQ-61 [always] Texts shall support placeholders {nome}, {cognome}, {evento}, {data}, {luogo}, {sessione}, {link}, {codice}.
- REQ-62 [event] When the admin clicks "Anteprima", the system shall render the email and WhatsApp version for a sample invitee.
- REQ-63 [event] When the admin or invitee clicks "Versione stampabile", the system shall produce a printable A5/A4 page (logo, event, name, session, QR, alt code).

Landing extras (F-15)
- REQ-64 [event] When a confirmed invitee clicks "Modifica prenotazione", the system shall let them change session and companions.
- REQ-65 [event] When the invitee clicks "Aggiungi al calendario", the system shall download an .ics file and offer a Google Calendar link.
- REQ-66 [event] When the invitee clicks "Richiedi assistenza" and sends a message, the system shall store it on the invitation and show it to the admin with badge "Richiesta assistenza".
- REQ-67 [always] The landing page shall link an "Informativa privacy" page (editable text in Impostazioni).
- REQ-68 [event] When the invitee updates telefono, email or data nozze on the landing, the system shall update the contact and log the change in the contact history.

Email tracking (F-16)
- REQ-69 [event] When the email provider reports consegna, apertura, click, bounce or disiscrizione, the system shall store the event with timestamp on the invitation and the contact "Eventi" section.
- REQ-70 [unwanted] If the managed email provider does not expose a given tracking event, then the system shall show "Non disponibile" for it instead of a fake value (interpreted).
- REQ-71 [event] When an unsubscribe is recorded, the system shall set the contact's consenso newsletter to false.

Reminder (F-22)
- REQ-72 [event] When it is the day before an event (09:00 Europe/Rome), the system shall email a reminder with session, QR and link to every "confermato" invitee who has an email.
- REQ-73 [unwanted] If a reminder was already sent for that invitation, then the system shall not send it again.
- REQ-74 [always] Admin can turn the reminder on/off per event and trigger "Invia promemoria ora".

Waiting list (F-23)
- REQ-75 [event] When an invitee meets "Posti esauriti"/"Sessione al completo" and clicks "Mettimi in lista d'attesa", the system shall set status "in attesa" with queue position.
- REQ-76 [event] When a seat frees (cancellation or reduced companions), the system shall email the first in queue "Si è liberato un posto" with a confirm link valid 24h.
- REQ-77 [unwanted] If the waiting invitee does not confirm within 24h, then the system shall offer the seat to the next in queue.
- REQ-78 [always] The admin event page shall show the waiting list with positions.

## Quality requirements
Q-8 Tag: Brand.Look  Scale: official logo visible and not stretched on login, landing, email  Meter: human + screenshot  Must: yes  Plan: yes
Q-9 Tag: Capacity.Integrity  Scale: over-booked seats from concurrent confirmations per session  Meter: 5 parallel confirms on 1 free seat  Must: 0  Plan: 0
Q-10 Tag: Reminder.Duplicates  Scale: duplicate reminders per invitation  Meter: trigger twice  Must: 0  Plan: 0
Q-11 Tag: Filters.Correctness  Scale: % contacts matching filter definition  Meter: seeded contacts, each filter  Must: 100  Plan: 100
Q-12 Tag: Landing.Speed  Scale: seconds to render landing on 4G  Meter: browser  Must: 3  Plan: 1.5
