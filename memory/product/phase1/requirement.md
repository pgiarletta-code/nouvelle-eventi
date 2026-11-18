# Phase 1 – MVP (phase-1)

Goal: one admin can create an event, invite contacts, send personal invitations (email or WhatsApp link); the invitee confirms on a personal page and gets a QR; an operator scans it at the door; the attendance appears in the contact's "Eventi" history. See ../overview.md (F-1…F-11). UI in Italian.

## Functional requirements
Auth
- REQ-1 [event] When a user submits valid email and password, the system shall open the area for their role (Admin → dashboard, Operatore → check-in).
- REQ-2 [unwanted] If credentials are wrong, then the system shall show "Credenziali non valide".
- REQ-3 [unwanted] If an Operatore opens an admin page, then the system shall redirect to the check-in screen.

Contacts
- REQ-4 [always] The system shall store contacts with nome, cognome, email, telefono, tipo (cliente/lead), fonte (Meta, Google Form, sito, landing page, manuale, import), sede, data nozze, consenso WhatsApp, consenso newsletter, note.
- REQ-5 [event] When the admin saves a new contact, the system shall show it in the contacts list.
- REQ-6 [unwanted] If email and telefono are both empty, then the system shall show "Inserisci almeno email o telefono".
- REQ-7 [event] When the admin imports an Excel (.xlsx) or CSV file, the system shall create the contacts and show "Importati X contatti, Y duplicati saltati".
- REQ-8 [unwanted] If an imported row has an email or phone already present, then the system shall skip it as duplicate.
- REQ-9 [always] The contacts list shall support search by name/email/phone and filter by tipo and sede.

Events
- REQ-10 [event] When the admin completes the guided creation form, the system shall create the event with nome, codice univoco (auto-generated, editable), tipologia (sfilata, presentazione collezione, open day, trunk show, incontro riservato, iniziativa promozionale, altro), descrizione, sede, indirizzo, data inizio, data fine, max partecipanti, immagine copertina, istruzioni, contatti organizzativi, link mappa, note riservate, stato.
- REQ-11 [unwanted] If nome, data inizio or sede is missing, or data fine is before data inizio, then the system shall block save with a field error.
- REQ-12 [always] Event stato shall be one of: in preparazione, inviti programmati, evento aperto, evento concluso, evento annullato, evento archiviato; admin can change it.
- REQ-13 [event] When the admin uploads a cover image, the system shall store it in object storage and show it on the event and landing page.
- REQ-14 [always] The event detail shall show counters: invitati, inviati, confermati, annullati, entrati.

Invitations
- REQ-15 [event] When the admin selects contacts (manual pick or filters tipo, sede, fonte, consenso WhatsApp, consenso newsletter) and clicks "Aggiungi invitati", the system shall create one invitation per contact with a random opaque token and an 6-8 char alphanumeric alternative code.
- REQ-16 [always] Before adding, the system shall show the recipient count.
- REQ-17 [unwanted] If a selected contact is already invited to that event, then the system shall exclude it and report "N già invitati esclusi".
- REQ-18 [always] The QR shall encode only the token (or the personal URL with the token), never personal data.
- REQ-19 [event] When the admin clicks "Invia email" for one or many invitations, the system shall send a branded Italian email via Resend with event info, personal link and QR, and record send date, channel "email", status "inviato".
- REQ-20 [unwanted] If the email send fails or the contact has no email, then the system shall mark the invitation "errore" with the reason.
- REQ-21 [event] When the admin clicks "WhatsApp" on an invitation, the system shall open wa.me with the contact's phone and a prefilled Italian message containing the personal link, and record send date with channel "whatsapp".
- REQ-22 [unwanted] If the contact has no phone, then the system shall disable the WhatsApp button with tooltip "Telefono mancante".
- REQ-23 [always] Invitation statuses: da inviare, inviato, errore, confermato, annullato, entrato.

Landing page (public, /invito/<token>)
- REQ-24 [event] When the invitee opens the personal link, the system shall show cover, event name, guest name, date, place, map link, instructions and their status.
- REQ-25 [event] When the invitee confirms with number of companions (0-5), the system shall set status "confermato" and show the QR code and alternative code.
- REQ-26 [unwanted] If confirmed attendees (guests + companions) would exceed max partecipanti, then the system shall show "Posti esauriti" and not confirm.
- REQ-27 [event] When the invitee clicks "Annulla partecipazione", the system shall set status "annullato".
- REQ-28 [event] When the invitee clicks "Scarica QR", the system shall download the QR as PNG.
- REQ-29 [unwanted] If the token is unknown, then the system shall show "Invito non trovato".
- REQ-30 [unwanted] If the event is annullato or concluso, then the system shall show the event status and hide confirm.
- REQ-31 [always] Every invitee change shall be immediately reflected in the admin event detail and contact history.

Check-in (Operatore and Admin)
- REQ-32 [always] The check-in screen shall let the operator select an event among non-archived events.
- REQ-33 [event] When a QR is scanned with the camera, the system shall validate the token and show a full-width result.
- REQ-34 [event] When the operator types an alternative code, the system shall validate it the same way.
- REQ-35 [event] When the operator searches a name, the system shall list matching invitations of the event with a "Registra ingresso" button.
- REQ-36 [event] When validation succeeds, the system shall show green "Accesso autorizzato" with name and companions, record check-in (event, date, exact time, contact, operator, device user-agent) and set status "entrato".
- REQ-37 [unwanted] If the invitation is already entrato, then the system shall show amber "Invito già utilizzato" with the first entry time and log the repeated attempt.
- REQ-38 [unwanted] If the token/code does not exist, then the system shall show red "Invito non valido".
- REQ-39 [unwanted] If the token belongs to another event, then the system shall show red "Evento diverso".
- REQ-40 [unwanted] If the invitation is annullato, then the system shall show red "Invito annullato".
- REQ-41 [always] The check-in screen shall show "Entrati: X / Confermati: Y" updated after each check-in.
- REQ-42 [event] When an invitation in "inviato" (not confirmed) is scanned, the system shall allow entry and record it (interpreted).

Contact "Eventi" section
- REQ-43 [always] Each contact detail shall have an "Eventi" section listing: evento, data invio, canale, stato consegna, data e ora accesso, mancata partecipazione (event concluso and not entered), note operatore (editable).

## Quality requirements
Q-1 Tag: Checkin.Speed  Scale: seconds from QR in frame to result shown  Meter: tester, 5 trials  Must: 3  Plan: 1.5
Q-2 Tag: QR.Security  Scale: personal data fields in QR payload  Meter: decode QR  Must: 0  Plan: 0
Q-3 Tag: Checkin.Integrity  Scale: duplicate "entrato" records for same invite from concurrent scans  Meter: 2 parallel API calls, 5 trials  Must: 0  Plan: 0
Q-4 Tag: Access.Isolation  Scale: admin endpoints reachable by operatore/anonymous  Meter: curl  Must: 0  Plan: 0
Q-5 Tag: Mobile.Layout  Scale: horizontal overflow on 390px for check-in and landing  Meter: browser 390x844  Must: 0  Plan: 0
Q-6 Tag: Email.Look  Scale: email renders branded with cover, link and QR visible  Meter: human  Must: yes  Plan: yes
Q-7 Tag: Import.Correctness  Scale: % rows correctly imported from valid CSV  Meter: 20-row CSV  Must: 100  Plan: 100
