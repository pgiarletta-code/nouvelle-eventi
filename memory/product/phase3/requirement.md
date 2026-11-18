# Phase 3 – Accessi avanzati e report (phase-3)

Goal: complete the event-day toolkit (unlisted guests, anomalies, notes, check-out, access points, "non autorizzato") and give the admin results: live room screen, per-event report, Excel export and post-event follow-up on contacts. Builds on Phases 1-2 (all earlier journeys stay valid). See ../overview.md F-17, F-18, F-25, F-26. UI in Italian.

## Functional requirements
Access points & operator permissions (F-17)
- REQ-79 [event] When the admin defines access points for an event (e.g. "Ingresso principale", "Ingresso VIP"), the system shall let the operator choose one on the check-in screen.
- REQ-80 [always] Every check-in record shall store the chosen access point.
- REQ-81 [always] Each operator user shall have a flag "può registrare ospiti fuori lista" editable by the admin in a "Utenti" page.
- REQ-82 [event] When the admin creates an operator user (nome, email, password), the system shall allow that user to log in to check-in.

Unlisted guest (F-17)
- REQ-83 [optional] Where the operator is authorized, the check-in screen shall show "Registra ospite fuori lista" (nome, cognome, telefono/email, accompagnatori, nota).
- REQ-84 [event] When the operator saves an unlisted guest, the system shall create or match the contact (by email/phone), create an invitation flagged "fuori lista" with status "entrato" and record the check-in.
- REQ-85 [unwanted] If an unauthorized operator calls the unlisted-guest action, then the system shall refuse with 403 and the UI shall not show the button.

Notes, anomalies, non autorizzato (F-17)
- REQ-86 [event] When the operator adds a note to a check-in, the system shall store it and show it in the contact "Eventi" section.
- REQ-87 [event] When the operator presses "Segnala anomalia" (tipo: QR illeggibile, persona diversa, comportamento, altro + testo), the system shall store the anomaly linked to event, invitation (optional) and operator.
- REQ-88 [always] The admin event page shall list anomalies with time, operator and text.
- REQ-89 [event] When the admin blocks an invitation ("Blocca accesso"), the system shall set it as non autorizzato.
- REQ-90 [unwanted] If a blocked invitation is scanned, then the system shall show red "Partecipante non autorizzato".

Check-out & access types (F-17)
- REQ-91 [optional] Where check-out is enabled for the event, the check-in screen shall offer a "Check-out" mode.
- REQ-92 [event] When a guest who entered is scanned in check-out mode, the system shall record the exit time and show "Uscita registrata".
- REQ-93 [unwanted] If a guest who never entered is scanned in check-out mode, then the system shall show amber "Nessun ingresso registrato".
- REQ-94 [event] When a guest with a recorded exit is scanned again in check-in mode, the system shall allow re-entry and flag it "accesso ripetuto".
- REQ-95 [always] The contact "Eventi" section shall show access type tags: primo accesso, accesso ripetuto, fuori fascia, autorizzato manualmente, fuori lista, check-out time.

Live room screen (F-25)
- REQ-96 [event] When the admin opens "Schermo live" for an event, the system shall show full-screen counters Entrati, Confermati, Presenti in sala (entrati minus usciti), per-session breakdown and the last 10 arrivals with time.
- REQ-97 [always] The live screen shall refresh automatically at least every 5 seconds without reload.
- REQ-98 [always] The live screen shall not show email, phone or reserved notes (interpreted).

Report & follow-up (F-18)
- REQ-99 [always] Each event shall have a "Report" tab with: invitati, inviti inviati per canale, aperture/click email, confermati, annullati, in lista d'attesa, entrati, mancata partecipazione, fuori lista, tasso di partecipazione (entrati/confermati %), breakdown per sede, per sessione, per canale, per fonte.
- REQ-100 [event] When the admin adds a follow-up activity to a contact (tipo: chiamata, appuntamento, preventivo, vendita, altro; data; esito; nota; evento collegato), the system shall show it in the contact's "Eventi" section under that event.
- REQ-101 [event] When the admin selects a report segment (e.g. "Entrati", "Mancata partecipazione") and clicks "Crea follow-up", the system shall create a pending follow-up "da contattare" for each contact in the segment.
- REQ-102 [always] A "Follow-up" list shall show pending activities filterable by evento, stato and tipo, with "Segna come fatto".

Excel export (F-26)
- REQ-103 [event] When the admin clicks "Esporta Excel" on an event, the system shall download an .xlsx with sheets "Invitati" (nome, cognome, email, telefono, sede, sessione, canale, data invio, stato, accompagnatori), "Presenze" (nome, ingresso, uscita, punto di accesso, operatore, flag) and "Riepilogo" (report counters).
- REQ-104 [unwanted] If an operator requests the export, then the system shall refuse with 403.

## Quality requirements
Q-13 Tag: Live.Freshness  Scale: seconds from check-in to appearing on live screen  Meter: browser, 5 trials  Must: 10  Plan: 5
Q-14 Tag: Report.Correctness  Scale: mismatches between report counters and invitation data  Meter: seeded event compare  Must: 0  Plan: 0
Q-15 Tag: Export.Correctness  Scale: rows missing/mismatched in xlsx vs DB  Meter: open file, compare  Must: 0  Plan: 0
Q-16 Tag: Privacy.Live  Scale: personal contact fields visible on live screen  Meter: inspect  Must: 0  Plan: 0
Q-17 Tag: Permission.Unlisted  Scale: unlisted guests created by unauthorized operators  Meter: API call  Must: 0  Plan: 0
